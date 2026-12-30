"""Bookings written directly, so a test can place a stay anywhere in time."""

from datetime import timedelta
from decimal import Decimal
from itertools import count

from django.utils import timezone

from apps.accounts.models import User
from apps.accounts.roles import ensure_staff_group
from apps.bookings.models import Booking, BookingStatus
from apps.core.dates import hotel_today
from apps.payments.models import Payment

_numbers = count()


def stored(user, room, start, nights=2, status=BookingStatus.CONFIRMED, online=False, paid=None):
    """A booking arriving `start` days from today, with its payment. Online ones are paid."""
    n = next(_numbers)
    check_in = hotel_today() + timedelta(days=start)
    total = Decimal("85.000") * nights
    booking = Booking.objects.create(
        reference=f"ALMA-S{n:05d}",
        idempotency_key=f"stored-{n}",
        request_fingerprint="f" * 64,
        user=user,
        room=room,
        room_type=room.room_type,
        check_in=check_in,
        check_out=check_in + timedelta(days=nights),
        guests_count=2,
        guest_name="Snapshot Name",
        guest_email="snapshot@example.test",
        guest_phone="+962700000000",
        room_name_en="Test",
        room_name_ar="اختبار",
        bed_en="b",
        bed_ar="b",
        area_sqm=30,
        nightly_rate=Decimal("85.000"),
        subtotal=total,
        discount_amount=Decimal("0.000"),
        total=total,
        status=status,
        terms_accepted_at=timezone.now(),
        terms_version=1,
        language="en",
    )
    paid = online if paid is None else paid
    Payment.objects.create(
        booking=booking,
        method=Payment.Method.ONLINE_SIMULATION if online else Payment.Method.PAY_AT_HOTEL,
        amount=total,
        status=Payment.Status.PAID if paid else Payment.Status.UNPAID,
        paid_at=timezone.now() if paid else None,
    )
    return booking


def make_staff(email="desk@example.test", *, role=True):
    staff = User.objects.create_user(email, "x-Long-pass-123", full_name="Desk")
    User.objects.filter(pk=staff.pk).update(is_staff=True)
    if role:
        staff.groups.add(ensure_staff_group()[0])
    return User.objects.get(pk=staff.pk)


def make_super(email="boss@example.test"):
    return User.objects.create_superuser(email, "x-Long-pass-123", full_name="Boss")
