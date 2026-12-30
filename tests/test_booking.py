"""Final confirmation: rules, revalidation, duplicates and simulated payment."""

from datetime import timedelta
from decimal import Decimal

import pytest

from apps.accounts.models import User
from apps.bookings import services
from apps.bookings.models import Booking, BookingStatus
from apps.core.dates import hotel_today
from apps.core.models import HotelProfile
from apps.offers.models import Offer
from apps.offers.services import NO_OFFER, OfferChoice
from apps.payments.models import Payment, PaymentAttempt
from apps.rooms.models import Room, RoomType
from apps.rooms.services import create_room_block

from .booking_helpers import (
    HOTEL,
    ONLINE,
    Checkout,
    decline_payments,
    stay_in,
    written,
)

pytestmark = pytest.mark.django_db
NOTHING = (0, 0, 0, 0)


@pytest.fixture
def deluxe(catalogue):
    return catalogue["classic-room"]


def fill(room_type, stay, make_user):
    """Sell every room of a type over a stay."""
    for n in range(room_type.rooms.filter(is_active=True).count()):
        other = make_user(f"other{n}@example.test")
        assert Checkout(other, room_type, stay, key=f"fill-{n}").confirm().kind == "confirmed"


@pytest.fixture
def make_user(db):
    return lambda email: User.objects.create_user(email, "x-Long-pass-123", full_name="Other")


# --- What a confirmation writes ----------------------------------------------


def test_pay_at_hotel_confirms_unpaid_with_snapshots(user, deluxe):
    outcome = Checkout(user, deluxe, stay_in(nights=4), special_requests="Quiet").confirm(HOTEL)
    booking = outcome.booking
    assert outcome.kind == "confirmed" and booking.status == BookingStatus.CONFIRMED
    assert (booking.subtotal, booking.discount_amount, booking.total) == (
        Decimal("340.000"),
        Decimal("51.000"),
        Decimal("289.000"),
    )
    assert booking.offer_name_en == "Stay Longer" and booking.room.room_number == "101"
    assert booking.room_name_en == "Classic Room" and booking.special_requests == "Quiet"
    assert booking.reference.startswith("ALMA-") and len(booking.reference) == 11
    payment = booking.payment
    assert (payment.status, payment.amount, payment.paid_at, payment.transaction_ref) == (
        "unpaid",
        Decimal("289.000"),
        None,
        None,
    )
    assert written() == (1, 1, 0, 1)


def test_online_simulation_confirms_paid_at_the_same_price(user, deluxe):
    booking = Checkout(user, deluxe, stay_in(nights=4)).confirm(ONLINE).booking
    assert booking.total == booking.payment.amount == Decimal("289.000")
    assert booking.payment.status == "paid" and booking.payment.paid_at
    assert booking.payment.transaction_ref.startswith("SIM-")
    attempt = PaymentAttempt.objects.get()
    assert (attempt.outcome, attempt.payment, attempt.attempt_number) == (
        "success",
        booking.payment,
        1,
    )


def test_history_keeps_what_was_sold(user, deluxe):
    booking = Checkout(user, deluxe, stay_in(nights=4)).confirm().booking
    RoomType.objects.update(nightly_price=Decimal("999.000"), name_en="Renamed")
    Offer.objects.update(discount_pct=Decimal("1"))
    booking.refresh_from_db()
    assert booking.total == Decimal("289.000") and booking.room_name_en == "Classic Room"


def test_fourth_decimal_rounds_half_up(user, deluxe):
    RoomType.objects.filter(pk=deluxe.pk).update(nightly_price=Decimal("85.005"))
    deluxe.refresh_from_db()
    Offer.objects.filter(slug="book-early").update(discount_pct=Decimal("10"))
    attempt = Checkout(user, deluxe, stay_in(nights=1))
    booking = attempt.confirm().booking
    assert (booking.discount_amount, booking.total) == (Decimal("8.501"), Decimal("76.504"))
    assert booking.total == attempt.quote.price.total


# --- The quote is checked again, never silently changed -----------------------


def test_a_changed_rate_needs_acceptance(user, deluxe):
    attempt = Checkout(user, deluxe)
    RoomType.objects.filter(pk=deluxe.pk).update(nightly_price=Decimal("90.000"))
    outcome = attempt.confirm(ONLINE)
    assert (outcome.kind, outcome.detail) == ("changed", "price")
    assert written() == NOTHING  # no attempt either


@pytest.mark.parametrize(
    "choice, detail", [(None, "price"), (OfferChoice.explicit("stay-longer"), "chosen_offer")]
)
def test_an_offer_that_stops_applying(user, deluxe, choice, detail):
    extra = {"choice": choice} if choice else {}
    attempt = Checkout(user, deluxe, stay_in(nights=4), **extra)
    Offer.objects.filter(slug="stay-longer").update(is_active=False)
    assert attempt.confirm().detail == detail and written() == NOTHING


@pytest.mark.parametrize(
    "choice, expected",
    [(None, "Stay Longer"), (OfferChoice.explicit("book-early"), "Book Early"), (NO_OFFER, "")],
)
def test_a_better_offer_added_later_changes_nothing(user, deluxe, choice, expected):
    extra = {"choice": choice} if choice else {}
    attempt = Checkout(user, deluxe, stay_in(nights=4), **extra)
    Offer.objects.create(
        slug="huge",
        title_en="Huge",
        title_ar="ضخم",
        description_en="d",
        description_ar="d",
        discount_pct=50,
        priority=1,
        applies_to_all_rooms=True,
    )
    booking = attempt.confirm().booking
    assert booking.offer_name_en.startswith(expected) and booking.total == attempt.quote.price.total


def test_new_terms_need_acceptance(user, deluxe):
    attempt = Checkout(user, deluxe)
    HotelProfile.objects.update(terms_version=2)
    assert attempt.confirm().detail == "terms" and written() == NOTHING


def test_midnight_can_end_an_early_booking_discount(user, deluxe):
    attempt = Checkout(user, deluxe, stay_in(days=14, nights=2))
    assert attempt.quote.offer.slug == "book-early"
    outcome = attempt.confirm(today=hotel_today() + timedelta(days=1))
    assert (outcome.kind, outcome.detail) == ("changed", "price") and written() == NOTHING


def test_an_arrival_that_is_now_past(user, deluxe):
    attempt = Checkout(user, deluxe, stay_in(days=0))
    outcome = attempt.confirm(today=hotel_today() + timedelta(days=1))
    assert outcome.detail == "dates" and written() == NOTHING


def test_a_room_type_switched_off(user, deluxe):
    attempt = Checkout(user, deluxe)
    RoomType.objects.filter(pk=deluxe.pk).update(is_active=False)
    assert attempt.confirm().detail == "room" and written() == NOTHING


# --- Inventory ----------------------------------------------------------------


def test_sold_out_and_the_day_of_departure(user, deluxe, make_user):
    stay = stay_in()
    attempt = Checkout(user, deluxe, stay)
    fill(deluxe, stay, make_user)
    assert attempt.confirm().kind == "unavailable"
    assert Booking.objects.count() == 10
    after = stay_in(days=32)  # arrives the day the others leave
    assert Checkout(user, deluxe, after, key="next").confirm().kind == "confirmed"


def test_maintenance_blocks_and_inactive_rooms_are_skipped(user, deluxe):
    stay = stay_in()
    create_room_block(
        Room.objects.get(room_number="101"), stay.check_in, stay.check_out, reason="r", actor=user
    )
    Room.objects.filter(room_number="102").update(is_active=False)
    assert Checkout(user, deluxe, stay).confirm().booking.room.room_number == "103"


def test_maintenance_cannot_cover_a_sold_room(user, deluxe):
    booking = Checkout(user, deluxe).confirm().booking
    with pytest.raises(Exception, match="has a booking"):
        create_room_block(booking.room, booking.check_in, booking.check_out, reason="r", actor=user)


def force_taken_room(monkeypatch, times):
    """Make room selection hand out an already sold room, to hit the database constraint."""
    real, calls = services._pick_room, []

    def pick(room_type, stay):
        calls.append(1)
        if len(calls) <= times:
            return Booking.objects.get().room
        return real(room_type, stay)

    monkeypatch.setattr(services, "_pick_room", pick)
    return calls


@pytest.mark.parametrize("conflicts, kind", [(1, "confirmed"), (2, "unavailable")])
def test_a_database_conflict_is_retried_once(user, deluxe, make_user, monkeypatch, conflicts, kind):
    stay = stay_in()
    Checkout(make_user("first@example.test"), deluxe, stay, key="first").confirm()
    calls = force_taken_room(monkeypatch, conflicts)
    assert Checkout(user, deluxe, stay).confirm(ONLINE).kind == kind
    assert len(calls) == 2
    made = 1 if kind == "confirmed" else 0
    assert written() == (1 + made, 1 + made, made, 1 + made)


# --- Failed payments and retries ----------------------------------------------


def test_a_declined_payment_records_only_the_attempt(user, deluxe):
    decline_payments(user)
    outcome = Checkout(user, deluxe).confirm(ONLINE)
    assert (outcome.kind, outcome.detail) == ("payment_failed", "simulated_decline")
    assert written() == (0, 0, 1, 0)
    attempt = PaymentAttempt.objects.get()
    assert (attempt.outcome, attempt.payment) == ("failure", None)


def test_repeating_a_failed_attempt_writes_nothing(user, deluxe):
    decline_payments(user)
    attempt = Checkout(user, deluxe)
    first = attempt.next_attempt_id()
    attempt.confirm(ONLINE, first)
    unused = attempt.next_attempt_id()
    for _ in range(3):
        assert attempt.confirm(ONLINE, first).kind == "payment_failed"
        assert attempt.next_attempt_id() == unused
    assert PaymentAttempt.objects.count() == 1
    attempt.confirm(ONLINE, unused)
    assert list(PaymentAttempt.objects.values_list("attempt_number", flat=True)) == [1, 2]


@pytest.mark.parametrize("retry, attempts", [(ONLINE, 3), (HOTEL, 2)])
def test_retry_or_switch_after_failures(user, deluxe, retry, attempts):
    decline_payments(user)
    attempt = Checkout(user, deluxe)
    attempt.confirm(ONLINE)
    attempt.confirm(ONLINE)
    user.groups.clear()
    assert attempt.confirm(retry).kind == "confirmed"
    assert written() == (1, 1, attempts, 1)
    assert PaymentAttempt.objects.filter(payment__isnull=False).count() == (retry == ONLINE)


def test_an_invented_attempt_id_is_refused(user, deluxe):
    assert Checkout(user, deluxe).confirm(ONLINE, "f" * 64).kind == "rejected"
    assert written() == NOTHING


# --- Duplicates: one rule on every path ---------------------------------------


@pytest.mark.parametrize("method", [HOTEL, ONLINE])
def test_a_repeated_submission_returns_the_same_booking(user, deluxe, method):
    attempt = Checkout(user, deluxe)
    used = attempt.next_attempt_id()
    first = attempt.confirm(ONLINE, used)
    again = attempt.confirm(method, used)
    assert again.kind == "existing" and again.booking == first.booking
    assert Payment.objects.get().method == ONLINE and written() == (1, 1, 1, 1)


def test_the_session_is_not_needed_to_recognise_a_repeat(user, deluxe):
    attempt = Checkout(user, deluxe)
    attempt.confirm()
    assert attempt.confirm(context=None).kind == "existing"


def test_a_repeat_after_cancellation_makes_no_second_booking(user, deluxe):
    attempt = Checkout(user, deluxe)
    attempt.confirm()
    Booking.objects.update(status=BookingStatus.CANCELLED)
    assert attempt.confirm().kind == "existing_cancelled" and Booking.objects.count() == 1


def test_one_key_cannot_book_other_details(user, deluxe):
    Checkout(user, deluxe).confirm()
    other = Checkout(user, deluxe, stay_in(days=60))
    assert other.confirm().kind == "different" and Booking.objects.count() == 1


def test_another_accounts_key_reveals_nothing(user, deluxe, make_user):
    Checkout(user, deluxe).confirm()
    stranger = Checkout(make_user("s@example.test"), deluxe, stay_in(days=60))
    outcome = stranger.confirm()
    assert outcome.kind == "rejected" and outcome.booking is None
    assert Booking.objects.count() == 1


@pytest.mark.parametrize("path", ["after the lock", "after a database conflict"])
@pytest.mark.parametrize(
    "who, kind", [("same", "existing"), ("changed", "different"), ("stranger", "rejected")]
)
def test_the_duplicate_rule_also_holds_later_on(
    user, deluxe, make_user, monkeypatch, path, who, kind
):
    Checkout(user, deluxe).confirm()
    repeat = {
        "same": lambda: Checkout(user, deluxe),
        "changed": lambda: Checkout(user, deluxe, special_requests="Other"),
        "stranger": lambda: Checkout(make_user("s@example.test"), deluxe),
    }[who]()
    # Hide the booking from the earlier checks, as if it had appeared in the meantime.
    real, calls = services.resolve_existing_booking, []
    hidden = 1 if path == "after the lock" else 2

    def resolve(*args):
        calls.append(1)
        return None if len(calls) <= hidden else real(*args)

    monkeypatch.setattr(services, "resolve_existing_booking", resolve)
    assert repeat.confirm().kind == kind
    assert len(calls) == hidden + 1 and written() == (1, 1, 0, 1)  # no retry on a match


@pytest.mark.parametrize(
    "overrides, kind",
    [
        ({"token": None}, "rejected"),
        ({"method": "card"}, "rejected"),
        ({"context": None}, "restart"),
    ],
)
def test_malformed_submissions(user, deluxe, overrides, kind):
    assert Checkout(user, deluxe).confirm(**overrides).kind == kind and written() == NOTHING


def test_a_token_for_another_account_or_other_details(user, deluxe, make_user):
    attempt = Checkout(user, deluxe)
    attempt.user = make_user("s@example.test")
    assert attempt.confirm().kind == "rejected"
    changed = Checkout(user, deluxe, stay_in(days=60))
    assert Checkout(user, deluxe).confirm(context=changed.context).kind == "restart"
    assert written() == NOTHING
