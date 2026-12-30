"""Staff actions on bookings and payments: guards, refunds, audit and released inventory."""

from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError

from apps.bookings import lifecycle
from apps.bookings.models import BookingStatus
from apps.bookings.presentation import payment_line
from apps.core.dates import hotel_today
from apps.rooms.availability import free_rooms
from apps.rooms.stay import Stay

from .stored import make_staff, stored

pytestmark = pytest.mark.django_db


@pytest.fixture
def staff(db):
    return make_staff()


def fresh(booking):
    booking.refresh_from_db()
    booking.payment.refresh_from_db()
    return booking, booking.payment


def free(booking):
    stay = Stay(booking.check_in, booking.check_out, 1)
    return free_rooms(stay).filter(pk=booking.room_id).exists()


def test_check_in_and_out_change_status_only(user, room, staff):
    booking = stored(user, room, 0, nights=3)
    lifecycle.check_in(booking.pk, staff)
    lifecycle.check_out(booking.pk, staff)
    after, _ = fresh(booking)
    assert after.status == BookingStatus.CHECKED_OUT
    assert (after.check_in, after.check_out) == (booking.check_in, booking.check_out)
    assert not free(after)  # an early check-out releases no nights
    events = list(after.events.values_list("previous_status", "new_status", "actor"))
    assert events == [
        ("confirmed", "checked_in", staff.pk),
        ("checked_in", "checked_out", staff.pk),
    ]


@pytest.mark.parametrize("start", [1, -2])
def test_check_in_only_during_the_stay(user, room, staff, start):
    booking = stored(user, room, start)
    with pytest.raises(ValidationError):
        lifecycle.check_in(booking.pk, staff)
    assert fresh(booking)[0].status == BookingStatus.CONFIRMED and not booking.events.exists()


@pytest.mark.parametrize(
    "action, status",
    [
        (lifecycle.check_out, BookingStatus.CONFIRMED),
        (lifecycle.check_in, BookingStatus.CANCELLED),
        (lifecycle.check_in, BookingStatus.CHECKED_OUT),
        (lifecycle.check_out, BookingStatus.CANCELLED),
    ],
)
def test_invalid_transitions(user, room, staff, action, status):
    booking = stored(user, room, 0, status=status)
    with pytest.raises(ValidationError):
        action(booking.pk, staff)
    assert fresh(booking)[0].status == status


def test_cancellation_releases_the_room_and_keeps_the_record(user, room, staff):
    booking = stored(user, room, 5)
    lifecycle.cancel(booking.pk, staff, "  Guest phoned  ")
    after, payment = fresh(booking)
    assert after.status == BookingStatus.CANCELLED and free(after)
    assert after.total == booking.total
    assert after.events.get().reason == "Guest phoned"
    assert payment.status == "unpaid" and payment_line(after) == ("No payment due", "0.000 JOD")


def test_an_online_demo_payment_is_refunded_with_the_cancellation(user, room, staff):
    booking = stored(user, room, 5, online=True)
    lifecycle.cancel(booking.pk, staff, "r")
    _, payment = fresh(booking)
    assert (payment.status, payment.refund_kind, payment.refunded_by) == (
        "refunded",
        "simulated",
        staff,
    )
    assert payment.refunded_amount == payment.amount and payment.refunded_at


@pytest.mark.parametrize("start", [0, -1])
def test_no_cancellation_on_or_after_arrival(user, room, staff, start):
    booking = stored(user, room, start, online=True)
    with pytest.raises(ValidationError, match="arrival date"):
        lifecycle.cancel(booking.pk, staff, "r")
    after, payment = fresh(booking)
    assert (after.status, payment.status) == ("confirmed", "paid")


def test_cancellation_needs_a_reason_and_happens_once(user, room, staff):
    booking = stored(user, room, 5)
    with pytest.raises(ValidationError):
        lifecycle.cancel(booking.pk, staff, "   ")
    lifecycle.cancel(booking.pk, staff, "r")
    with pytest.raises(ValidationError):
        lifecycle.cancel(booking.pk, staff, "again")
    assert booking.events.count() == 1


def test_hotel_payment_is_recorded_once_in_full(user, room, staff):
    booking = stored(user, room, -5, status=BookingStatus.CHECKED_OUT)
    lifecycle.record_payment(booking.pk, staff)
    after, payment = fresh(booking)
    assert (payment.status, payment.recorded_by, payment.amount) == ("paid", staff, after.total)
    with pytest.raises(ValidationError, match="already"):
        lifecycle.record_payment(booking.pk, staff)
    assert after.events.count() == 1


def test_no_payment_on_a_cancelled_or_online_booking(user, room, staff):
    cancelled = stored(user, room, 5, status=BookingStatus.CANCELLED)
    online = stored(user, room, 20, online=True)
    for booking in (cancelled, online):
        with pytest.raises(ValidationError):
            lifecycle.record_payment(booking.pk, staff)


def test_manual_refund_only_after_cancellation_once_and_confirmed(user, room, staff):
    booking = stored(user, room, 5, paid=True)
    with pytest.raises(ValidationError):  # not cancelled yet
        lifecycle.record_refund(booking.pk, staff, "", handled=True)
    lifecycle.cancel(booking.pk, staff, "r")
    after, payment = fresh(booking)
    assert payment.status == "paid" and payment_line(after)[0] == "Manual refund pending"
    with pytest.raises(ValidationError, match="actually handled"):
        lifecycle.record_refund(booking.pk, staff, "", handled=False)
    lifecycle.record_refund(booking.pk, staff, "Cash returned", handled=True)
    after, payment = fresh(booking)
    assert (payment.status, payment.refund_kind, payment.refund_note) == (
        "refunded",
        "manual",
        "Cash returned",
    )
    assert payment_line(after)[0] == "Refunded by the hotel"
    with pytest.raises(ValidationError):
        lifecycle.record_refund(booking.pk, staff, "", handled=True)


def test_dates_are_judged_in_amman(user, room, staff):
    booking = stored(user, room, 1)
    lifecycle.check_in(booking.pk, staff, today=hotel_today() + timedelta(days=1))
    assert fresh(booking)[0].status == BookingStatus.CHECKED_IN
