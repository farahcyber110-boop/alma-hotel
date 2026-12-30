"""Database-level guarantees on real PostgreSQL."""

from datetime import date
from decimal import Decimal

import pytest
from django.db import IntegrityError, connection, transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.core.models import HotelProfile
from apps.offers.models import Offer
from apps.payments.models import Payment, PaymentAttempt
from apps.rooms.models import RoomBlock, RoomImage, RoomType

pytestmark = pytest.mark.django_db


def rejected(constraint, fn):
    with pytest.raises(IntegrityError) as error, transaction.atomic():
        fn()
    assert constraint in str(error.value)


def test_runs_on_postgresql():
    assert connection.vendor == "postgresql"


@pytest.mark.parametrize(
    "check_in, check_out",
    [
        (date(2030, 1, 10), date(2030, 1, 14)),  # identical
        (date(2030, 1, 9), date(2030, 1, 11)),  # overlaps the start
        (date(2030, 1, 13), date(2030, 1, 16)),  # overlaps the end
        (date(2030, 1, 11), date(2030, 1, 12)),  # inside
    ],
)
def test_overlapping_stay_is_rejected(make_booking, check_in, check_out):
    make_booking()
    rejected("booking_room_no_overlap", lambda: make_booking(check_in, check_out))


def test_adjacent_stays_are_allowed(make_booking):
    make_booking()
    make_booking(date(2030, 1, 14), date(2030, 1, 16))
    make_booking(date(2030, 1, 8), date(2030, 1, 10))


def test_only_cancellation_releases_nights(make_booking):
    make_booking(status="cancelled")
    make_booking(status="checked_out")
    rejected("booking_room_no_overlap", make_booking)


@pytest.mark.parametrize(
    "constraint, overrides",
    [
        ("booking_checkout_after_checkin", {"check_out": date(2030, 1, 10)}),
        ("booking_guests_min", {"guests_count": 0}),
        ("booking_total_matches", {"total": Decimal("288.000")}),
        (
            "booking_discount_within_subtotal",
            {"discount_amount": Decimal("341.000"), "total": Decimal("0")},
        ),
        ("booking_currency_jod", {"currency": "USD"}),
    ],
)
def test_booking_checks(make_booking, constraint, overrides):
    # An empty date range raises the check before the exclusion constraint matters.
    rejected(constraint, lambda: make_booking(**overrides))


def test_email_is_unique_regardless_of_case(user):
    other = User.objects.create_user("other@example.test", "x-Long-pass-123", full_name="O")
    rejected(
        "user_email_ci_unique",
        lambda: User.objects.filter(pk=other.pk).update(email="GUEST@example.test"),
    )


def test_email_is_normalised_and_looked_up_case_insensitively(db):
    created = User.objects.create_user("  Mixed@Example.TEST ", "x-Long-pass-123", full_name="M")
    assert created.email == "mixed@example.test"
    assert User.objects.get_by_natural_key("MIXED@example.test") == created
    assert created.password != "x-Long-pass-123"


def test_hotel_profile_is_a_single_row(db):
    rejected("hotelprofile_singleton", lambda: HotelProfile.objects.create(pk=2))


def test_payment_refund_and_paid_rules(make_booking, user):
    payment = Payment.objects.create(
        booking=make_booking(), method="pay_at_hotel", amount=Decimal("289.000")
    )
    rows = Payment.objects.filter(pk=payment.pk)
    rejected("payment_paid_requires_time", lambda: rows.update(status="paid"))
    rows.update(status="paid", paid_at=timezone.now())

    complete = dict(
        status="refunded",
        refunded_at=timezone.now(),
        refunded_by=user,
        refunded_amount=Decimal("289.000"),
        refund_kind="manual",
    )
    # Each missing or wrong field must fail on its own, including NULLs.
    for field, bad in [
        ("refunded_at", None),
        ("refunded_by", None),
        ("refunded_amount", None),
        ("refunded_amount", Decimal("100.000")),
        ("refund_kind", ""),
    ]:
        rejected(
            "payment_refund_complete", lambda f=field, b=bad: rows.update(**{**complete, f: b})
        )
    rejected("payment_refund_complete", lambda: rows.update(refund_kind="manual"))
    assert rows.update(**complete) == 1


def test_attempt_number_is_unique_per_checkout(user):
    values = dict(
        idempotency_key="k", attempt_number=1, user=user, outcome="failure", amount=Decimal("1")
    )
    PaymentAttempt.objects.create(attempt_id="a", **values)
    rejected(
        "attempt_key_number_unique",
        lambda: PaymentAttempt.objects.create(attempt_id="b", **values),
    )


def test_only_one_cover_image_per_room_type(room_type):
    other = RoomType.objects.get(pk=room_type.pk)
    other.pk, other.slug = None, "other-type"
    other.save()

    def image(owner, is_cover):
        return RoomImage.objects.create(
            room_type=owner, image="rooms/x.webp", alt_en="a", alt_ar="a", is_cover=is_cover
        )

    image(room_type, True)
    image(room_type, False)
    image(room_type, False)
    image(other, True)
    rejected("roomimage_one_cover", lambda: image(room_type, True))


@pytest.mark.parametrize(
    "percent, allowed",
    [("-1", False), ("0", False), ("0.01", True), ("100", True), ("100.01", False)],
)
def test_offer_discount_bounds(db, percent, allowed):
    def create():
        Offer.objects.create(
            slug="o",
            title_en="o",
            title_ar="o",
            description_en="o",
            description_ar="o",
            priority=1,
            discount_pct=Decimal(percent),
        )

    if allowed:
        create()
    else:
        rejected("offer_discount_range", create)


@pytest.mark.parametrize(
    "end, allowed",
    [(date(2030, 1, 9), False), (date(2030, 1, 10), False), (date(2030, 1, 11), True)],
)
def test_room_block_must_end_after_it_starts(room, user, end, allowed):
    def create():
        RoomBlock.objects.create(
            room=room, start_date=date(2030, 1, 10), end_date=end, reason="r", created_by=user
        )

    if allowed:
        create()
    else:
        rejected("roomblock_end_after_start", create)
