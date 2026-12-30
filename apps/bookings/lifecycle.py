"""Staff actions on confirmed bookings and their payments.

Each runs in one transaction, locks in the shared order (RoomType → Room → Booking → Payment),
re-reads under the lock before checking any rule, and leaves a BookingEvent naming the actor.
Nothing is ever deleted and no money moves.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.bookings.models import Booking, BookingEvent, BookingStatus
from apps.core.dates import hotel_today
from apps.payments.models import Payment
from apps.rooms.models import Room
from apps.rooms.services import lock_room_types

CHECK_IN, CHECK_OUT, CANCEL = "check-in", "check-out", "cancel"
RECORD_PAYMENT, RECORD_REFUND = "record-payment", "record-refund"


# --- What is allowed, used both to offer an action and to enforce it ------------


def refusal(action, booking, payment, today=None):
    """Why the action is not allowed now, or None."""
    today = today or hotel_today()
    status = booking.status
    if action == CHECK_IN:
        if status != BookingStatus.CONFIRMED:
            return _("Only a confirmed booking can be checked in.")
        if not booking.check_in <= today < booking.check_out:
            return _("Check-in is possible only during the booked stay.")
    elif action == CHECK_OUT:
        if status != BookingStatus.CHECKED_IN:
            return _("Only a checked-in booking can be checked out.")
    elif action == CANCEL:
        if status != BookingStatus.CONFIRMED:
            return _("Only a confirmed booking can be cancelled.")
        if today >= booking.check_in:
            return _("A booking cannot be cancelled on or after its arrival date.")
    elif action == RECORD_PAYMENT:
        if status == BookingStatus.CANCELLED:
            return _("No payment can be recorded on a cancelled booking.")
        if payment.method != Payment.Method.PAY_AT_HOTEL or payment.status != Payment.Status.UNPAID:
            return _("This payment has already been recorded.")
    elif action == RECORD_REFUND:
        if (
            status != BookingStatus.CANCELLED
            or payment.method != Payment.Method.PAY_AT_HOTEL
            or payment.status != Payment.Status.PAID
        ):
            return _("A manual refund applies only to a cancelled booking paid at the hotel.")
    else:
        return _("Unknown action.")
    return None


def _require(action, booking, payment, today):
    reason = refusal(action, booking, payment, today)
    if reason:
        raise ValidationError(reason)


def _lock(booking_pk):
    booking = Booking.objects.select_for_update().get(pk=booking_pk)
    return booking, Payment.objects.select_for_update().get(booking=booking)


def _record(booking, actor, previous, reason=""):
    BookingEvent.objects.create(
        booking=booking,
        previous_status=previous,
        new_status=booking.status,
        actor=actor,
        reason=reason[:200],
    )


def _move(booking, actor, status, reason=""):
    previous, booking.status = booking.status, status
    booking.save(update_fields=["status", "updated_at"])
    _record(booking, actor, previous, reason)


# --- The actions ---------------------------------------------------------------


@transaction.atomic
def check_in(booking_pk, actor, *, today=None):
    booking, payment = _lock(booking_pk)
    _require(CHECK_IN, booking, payment, today)
    _move(booking, actor, BookingStatus.CHECKED_IN)


@transaction.atomic
def check_out(booking_pk, actor, *, today=None):
    """Status only: the booked dates and their nights stay as they were."""
    booking, payment = _lock(booking_pk)
    _require(CHECK_OUT, booking, payment, today)
    _move(booking, actor, BookingStatus.CHECKED_OUT)


@transaction.atomic
def cancel(booking_pk, actor, reason, *, today=None):
    """Free cancellation before arrival. An online demo payment is refunded in the same step."""
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(_("Give a reason for the cancellation."))
    # Read first to learn which inventory to lock, then take the locks and read again.
    seen = Booking.objects.select_related("room").get(pk=booking_pk)
    lock_room_types(seen.room_type_id, seen.room.room_type_id)
    Room.objects.select_for_update().get(pk=seen.room_id)
    booking, payment = _lock(booking_pk)
    _require(CANCEL, booking, payment, today)

    _move(booking, actor, BookingStatus.CANCELLED, reason)
    if payment.method == Payment.Method.ONLINE_SIMULATION and payment.status == Payment.Status.PAID:
        _refund(payment, actor, Payment.RefundKind.SIMULATED, "")


@transaction.atomic
def record_payment(booking_pk, actor):
    booking, payment = _lock(booking_pk)
    _require(RECORD_PAYMENT, booking, payment, None)
    if payment.amount != booking.total:
        raise ValidationError(_("The payment amount does not match the booking total."))
    payment.status, payment.paid_at, payment.recorded_by = (
        Payment.Status.PAID,
        timezone.now(),
        actor,
    )
    payment.save(update_fields=["status", "paid_at", "recorded_by", "updated_at"])
    _record(booking, actor, booking.status, "Payment recorded at the hotel")


@transaction.atomic
def record_refund(booking_pk, actor, note, *, handled):
    """Note a refund the hotel has already made by its own means."""
    booking, payment = _lock(booking_pk)
    _require(RECORD_REFUND, booking, payment, None)
    if not handled:
        raise ValidationError(_("Confirm that the hotel has actually handled the refund."))
    _refund(payment, actor, Payment.RefundKind.MANUAL, (note or "").strip())
    _record(booking, actor, booking.status, "Manual refund recorded")


def _refund(payment, actor, kind, note):
    payment.status = Payment.Status.REFUNDED
    payment.refunded_at = timezone.now()
    payment.refunded_by = actor
    payment.refunded_amount = payment.amount
    payment.refund_kind = kind
    payment.refund_note = note[:200]
    payment.save()
