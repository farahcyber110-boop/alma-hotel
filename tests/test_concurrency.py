"""Races on real PostgreSQL connections: one thread is one connection."""

from threading import Barrier, Thread

import pytest
from django.core.exceptions import ValidationError
from django.db import connection, transaction

from apps.accounts.models import User
from apps.bookings import lifecycle
from apps.bookings.models import Booking
from apps.rooms.models import Room, RoomBlock
from apps.rooms.services import check_room_change, create_room_block, lock_room_types

from .booking_helpers import HOTEL, ONLINE, Checkout, stay_in, written
from .stored import make_staff

pytestmark = pytest.mark.django_db(transaction=True)


def run(call, results, index):
    try:
        results[index] = call()
    except Exception as error:  # handed to the test to inspect
        results[index] = error
    finally:
        connection.close()


def race(*calls):
    """Start every call at the same moment."""
    barrier, results = Barrier(len(calls)), [None] * len(calls)

    def waiting(call):
        def start():
            barrier.wait()
            return call()

        return start

    threads = [Thread(target=run, args=(waiting(c), results, i)) for i, c in enumerate(calls)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)
    assert not any(thread.is_alive() for thread in threads), "deadlock or hang"
    return results


def kinds(results):
    return sorted(getattr(r, "kind", type(r).__name__) for r in results)


def test_two_guests_and_the_last_room(user, room_type, room):
    other = User.objects.create_user("o@example.test", "x-Long-pass-123", full_name="O")
    first = Checkout(user, room_type, key="a")
    second = Checkout(other, room_type, key="b")
    assert kinds(race(first.confirm, second.confirm)) == ["confirmed", "unavailable"]
    assert written() == (1, 1, 0, 1)


@pytest.mark.parametrize("method", [HOTEL, ONLINE])
def test_the_same_submission_twice_at_once(user, room_type, room, method):
    attempt = Checkout(user, room_type)
    used = attempt.next_attempt_id()
    results = race(*[lambda: attempt.confirm(method, used)] * 2)
    assert kinds(results) == ["confirmed", "existing"]
    assert results[0].booking == results[1].booking
    assert written() == (1, 1, 1 if method == ONLINE else 0, 1)


def test_booking_against_maintenance(user, room_type, room):
    attempt, stay = Checkout(user, room_type), stay_in()

    def block():
        return create_room_block(room, stay.check_in, stay.check_out, reason="r", actor=user)

    booked, blocked = race(attempt.confirm, block)
    assert Booking.objects.count() + RoomBlock.objects.count() == 1
    if Booking.objects.exists():
        assert booked.kind == "confirmed" and isinstance(blocked, ValidationError)
    else:
        assert booked.kind == "unavailable"


def test_confirmation_waits_for_the_room_type_lock(user, room_type, room):
    """Proves the serialisation itself, not just a lucky ordering."""
    attempt, results = Checkout(user, room_type), [None]
    thread = Thread(target=run, args=(attempt.confirm, results, 0))
    with transaction.atomic():
        lock_room_types(room_type.pk)
        thread.start()
        thread.join(1.5)
        assert thread.is_alive() and not Booking.objects.exists()
    thread.join(30)
    assert results[0].kind == "confirmed"


def test_cancellation_against_a_new_booking_for_the_last_room(user, room_type, room):
    other = User.objects.create_user("o@example.test", "x-Long-pass-123", full_name="O")
    staff = make_staff()
    booked = Checkout(other, room_type, key="old").confirm().booking
    attempt = Checkout(user, room_type, key="new")

    def cancel():
        lifecycle.cancel(booked.pk, staff, "r")

    cancelled, result = race(cancel, attempt.confirm)
    assert cancelled is None
    booked.refresh_from_db()
    assert booked.status == "cancelled"
    # Either order is valid; the room is never sold twice.
    assert result.kind in ("confirmed", "unavailable")
    live = Booking.objects.exclude(status="cancelled").count()
    assert live == (result.kind == "confirmed")


def test_two_staff_record_one_payment(user, room_type, room):
    first, second = make_staff("a@example.test"), make_staff("b@example.test")
    booking = Checkout(user, room_type).confirm().booking
    results = race(
        lambda: lifecycle.record_payment(booking.pk, first),
        lambda: lifecycle.record_payment(booking.pk, second),
    )
    assert sorted(type(r).__name__ for r in results) == ["NoneType", "ValidationError"]
    assert booking.events.filter(reason="Payment recorded at the hotel").count() == 1
    booking.payment.refresh_from_db()
    assert booking.payment.status == "paid"


def test_taking_a_room_out_of_service_against_a_booking(user, room_type, room):
    attempt = Checkout(user, room_type)

    @transaction.atomic
    def deactivate():
        check_room_change(room.pk, room_type.pk, False)
        Room.objects.filter(pk=room.pk).update(is_active=False)

    result, deactivated = race(attempt.confirm, deactivate)
    room.refresh_from_db()
    if result.kind == "confirmed":
        assert room.is_active and isinstance(deactivated, ValidationError)
    else:
        assert result.kind == "unavailable" and not room.is_active
