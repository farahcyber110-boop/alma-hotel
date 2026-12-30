"""Build a checkout the way the views do, without going through them."""

from datetime import timedelta

from django.contrib.auth.models import Group
from django.utils import timezone

from apps.bookings import checkout, services
from apps.bookings.models import Booking, BookingEvent
from apps.bookings.quotes import build_quote
from apps.core.dates import hotel_today
from apps.core.models import HotelProfile
from apps.offers.services import AUTO
from apps.payments.models import Payment, PaymentAttempt
from apps.payments.services import FAILURE_GROUP
from apps.rooms.stay import Stay

HOTEL = Payment.Method.PAY_AT_HOTEL
ONLINE = Payment.Method.ONLINE_SIMULATION


def stay_in(days=30, nights=2, guests=2):
    start = hotel_today() + timedelta(days=days)
    return Stay(start, start + timedelta(days=nights), guests)


def make_profile():
    return HotelProfile.objects.get_or_create(
        pk=1,
        defaults={
            "name_en": "ALMA Hotel Amman",
            "name_ar": "فندق ألمى عمّان",
            "address_en": "Amman, Jordan",
            "address_ar": "عمّان، الأردن",
            "phone": "+962 0 0000 0000",
            "email": "hotel@example.test",
            "location_url": "https://example.test/map",
            "terms_en": "t",
            "terms_ar": "ش",
            "privacy_en": "p",
            "privacy_ar": "خ",
        },
    )[0]


def decline_payments(user):
    user.groups.add(Group.objects.get_or_create(name=FAILURE_GROUP)[0])


class Checkout:
    """One accepted quote, ready to confirm as often as a test likes."""

    def __init__(self, user, room_type, stay=None, choice=AUTO, key="k1", **guest):
        profile = make_profile()
        stay = stay or stay_in()
        self.user = user
        self.quote = build_quote(room_type, stay, choice)
        snapshot = checkout.quote_snapshot(self.quote, profile.terms_version)
        guest = {
            "guest_name": "Test Guest",
            "guest_email": "guest@example.test",
            "guest_phone": "+962 7 0000 0000",
            "special_requests": "",
        } | guest
        self.token = {
            "u": user.pk,
            "k": key,
            "f": checkout.fingerprint(snapshot, guest),
            "q": snapshot,
        }
        self.context = services.Context(
            stay_choice=(
                room_type.pk,
                stay.check_in.isoformat(),
                stay.check_out.isoformat(),
                stay.guests,
                choice.mode,
                choice.slug,
            ),
            guest=guest,
            accepted_at=timezone.now(),
        )

    def next_attempt_id(self):
        key = self.token["k"]
        return checkout.attempt_id(key, services.next_attempt_number(key))

    def confirm(self, method=HOTEL, attempt_id=None, **overrides):
        arguments = {
            "token": self.token,
            "method": method,
            "attempt_id": attempt_id or self.next_attempt_id(),
            "context": self.context,
            "language": "en",
        }
        return services.confirm_booking(self.user, **(arguments | overrides))


def written():
    """Rows that exist: bookings, payments, attempts, events."""
    models = (Booking, Payment, PaymentAttempt, BookingEvent)
    return tuple(model.objects.count() for model in models)
