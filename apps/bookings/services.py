"""Final confirmation: the only code that allocates a room.

The order follows docs/STAGE_00_PLAN.md, section 2: duplicate check, lock the room type and
offer, duplicate check again, revalidate the signed quote, pick a room, simulate payment, write
everything, commit.
"""

import logging
import secrets
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Max
from django.utils import timezone

from apps.bookings import checkout
from apps.bookings.models import Booking, BookingEvent, BookingStatus
from apps.bookings.pricing import price_stay
from apps.core.dates import hotel_today
from apps.core.models import HotelProfile
from apps.offers.models import Offer
from apps.offers.services import OfferChoice, ineligibility
from apps.payments import services as payments
from apps.payments.models import Payment, PaymentAttempt
from apps.rooms.availability import free_rooms
from apps.rooms.services import lock_room_types
from apps.rooms.stay import validate_stay

logger = logging.getLogger(__name__)

REFERENCE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"  # no 0/O or 1/I/L

# Outcome kinds
CONFIRMED = "confirmed"
EXISTING = "existing"  # this exact checkout was already booked
EXISTING_CANCELLED = "existing_cancelled"
PAYMENT_FAILED = "payment_failed"
CHANGED = "changed"  # the accepted quote no longer holds; `detail` says which part
UNAVAILABLE = "unavailable"
DIFFERENT = "different"  # the key already booked other details
REJECTED = "rejected"  # reveals nothing
RESTART = "restart"  # nothing booked and no checkout in the session


@dataclass(frozen=True)
class Outcome:
    kind: str
    booking: Booking | None = None
    detail: str = ""


@dataclass(frozen=True)
class Context:
    """The session's side of a checkout."""

    stay_choice: tuple  # room type pk, check-in, check-out, guests, offer mode, offer slug
    guest: dict
    accepted_at: datetime


def resolve_existing_booking(user, key, fingerprint):
    """The only code that may hand back an existing booking. None means: carry on."""
    booking = Booking.objects.filter(idempotency_key=key).first()  # by key alone
    if booking is None:
        return None
    if booking.user_id != user.pk:
        logger.warning("Checkout key of booking %s used by account %s", booking.pk, user.pk)
        return Outcome(REJECTED)
    if booking.request_fingerprint != fingerprint:
        return Outcome(DIFFERENT)
    if booking.status == BookingStatus.CANCELLED:
        return Outcome(EXISTING_CANCELLED, booking)
    return Outcome(EXISTING, booking)


def next_attempt_number(key):
    last = PaymentAttempt.objects.filter(idempotency_key=key).aggregate(n=Max("attempt_number"))
    return (last["n"] or 0) + 1


def confirm_booking(user, *, token, method, attempt_id, context, language, today=None):
    """Confirm one checkout, at most once. `token` is the signed payload, already read."""
    if token is None or token["u"] != user.pk or method not in Payment.Method.values:
        return Outcome(REJECTED)
    key, mark = token["k"], token["f"]
    found = resolve_existing_booking(user, key, mark)
    if found:
        return found
    if context is None:
        return Outcome(RESTART)
    accepted = token["q"]
    choice = tuple(
        accepted[f]
        for f in ("room_type", "check_in", "check_out", "guests", "offer_mode", "offer_slug")
    )
    if context.stay_choice != choice or checkout.fingerprint(accepted, context.guest) != mark:
        return Outcome(RESTART)

    for _attempt in (1, 2):  # one retry, as a whole new transaction with the same locks
        try:
            with transaction.atomic():
                return _confirm_locked(
                    user,
                    token,
                    method,
                    attempt_id,
                    context,
                    language,
                    today or hotel_today(),
                )
        except IntegrityError:
            found = resolve_existing_booking(user, key, mark)
            if found:
                return found
    return Outcome(UNAVAILABLE)


def _confirm_locked(user, token, method, attempt_id, context, language, today):
    key, mark, accepted = token["k"], token["f"], token["q"]
    room_type = lock_room_types(accepted["room_type"]).get(accepted["room_type"])
    offer = None
    if accepted["offer"]:
        offer = Offer.objects.select_for_update().filter(pk=accepted["offer"]).first()

    # A simultaneous duplicate was waiting on the lock and now sees the first result.
    found = resolve_existing_booking(user, key, mark)
    if found:
        return found

    online = method == Payment.Method.ONLINE_SIMULATION
    if online:
        if PaymentAttempt.objects.filter(
            attempt_id=attempt_id,
            idempotency_key=key,
            user=user,
            outcome=PaymentAttempt.Outcome.FAILURE,
        ).exists():
            return Outcome(PAYMENT_FAILED, detail="repeat")  # shown again, nothing written
        number = next_attempt_number(key)
        if attempt_id != checkout.attempt_id(key, number):
            return Outcome(REJECTED)

    changed, stay, price = _revalidate(accepted, room_type, offer, today)
    if changed:
        return Outcome(CHANGED, detail=changed)

    room = _pick_room(room_type, stay)
    if room is None:
        return Outcome(UNAVAILABLE)

    if online:
        attempt = PaymentAttempt(
            attempt_id=attempt_id,
            idempotency_key=key,
            attempt_number=number,
            user=user,
            amount=price.total,
        )
        reason = payments.simulate(user)
        if reason:
            # Only the attempt is written: no booking, payment or allocation.
            attempt.outcome, attempt.reason_code = PaymentAttempt.Outcome.FAILURE, reason
            attempt.save()
            return Outcome(PAYMENT_FAILED, detail=reason)

    booking = Booking.objects.create(
        reference=_new_reference(),
        idempotency_key=key,
        request_fingerprint=mark,
        user=user,
        room=room,
        room_type=room_type,
        offer=offer,
        check_in=stay.check_in,
        check_out=stay.check_out,
        guests_count=stay.guests,
        room_name_en=room_type.name_en,
        room_name_ar=room_type.name_ar,
        bed_en=room_type.bed_en,
        bed_ar=room_type.bed_ar,
        area_sqm=room_type.area_sqm,
        offer_name_en=offer.title_en if offer else "",
        offer_name_ar=offer.title_ar if offer else "",
        offer_discount_pct=offer.discount_pct if offer else None,
        nightly_rate=price.nightly_rate,
        subtotal=price.subtotal,
        discount_amount=price.discount,
        total=price.total,
        terms_accepted_at=context.accepted_at,
        terms_version=accepted["terms"],
        language=language,
        **context.guest,
    )
    payment = Payment.objects.create(
        booking=booking,
        method=method,
        amount=price.total,
        status=Payment.Status.PAID if online else Payment.Status.UNPAID,
        paid_at=timezone.now() if online else None,
        transaction_ref=f"SIM-{secrets.token_hex(8).upper()}" if online else None,
    )
    if online:
        attempt.outcome, attempt.payment = PaymentAttempt.Outcome.SUCCESS, payment
        attempt.save()
    BookingEvent.objects.create(booking=booking, new_status=booking.status, actor=user)
    return Outcome(CONFIRMED, booking)


def _revalidate(accepted, room_type, offer, today):
    """Compare today's facts with the signed quote. The quoted offer is checked, never swapped."""
    try:
        stay = validate_stay(
            date.fromisoformat(accepted["check_in"]),
            date.fromisoformat(accepted["check_out"]),
            accepted["guests"],
            today=today,
        )
    except ValidationError:
        return "dates", None, None
    if room_type is None or not room_type.is_active or stay.guests > room_type.max_guests:
        return "room", None, None
    if accepted["offer"] and (offer is None or ineligibility(offer, room_type, stay, today=today)):
        explicit = accepted["offer_mode"] == OfferChoice.EXPLICIT
        return "chosen_offer" if explicit else "price", None, None
    price = price_stay(room_type.nightly_price, stay.nights, offer.discount_pct if offer else None)
    if (price.nightly_rate, price.discount, price.total) != tuple(
        Decimal(accepted[f]) for f in ("rate", "discount", "total")
    ):
        return "price", None, None
    profile = HotelProfile.objects.filter(pk=1).first()
    if profile is None or profile.terms_version != accepted["terms"]:
        return "terms", None, None
    return "", stay, price


def _pick_room(room_type, stay):
    """The first free active room by number, locked."""
    return free_rooms(stay).filter(room_type=room_type).select_for_update(of=("self",)).first()


def _new_reference():
    return "ALMA-" + "".join(secrets.choice(REFERENCE_ALPHABET) for _ in range(6))
