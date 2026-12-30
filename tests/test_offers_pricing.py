"""Offer rules, prices and quotes (OF01-OF07, PR01, PR06) against the seeded catalogue."""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.utils import translation

from apps.bookings.pricing import price_stay
from apps.bookings.quotes import build_quote
from apps.offers.models import Offer
from apps.offers.services import (
    AUTO,
    NO_OFFER,
    OfferChoice,
    current_offers,
    ineligibility,
    problem_message,
    room_types_for_offer,
)
from apps.rooms.models import RoomType
from apps.rooms.stay import Stay

TODAY = date(2030, 1, 1)


def stay(days_ahead=1, nights=1, guests=2):
    check_in = TODAY + timedelta(days=days_ahead)
    return Stay(check_in, check_in + timedelta(days=nights), guests)


def quote(catalogue, slug, choice=AUTO, **kwargs):
    return build_quote(catalogue[slug], stay(**kwargs), choice, today=TODAY)


def offer(slug):
    return Offer.objects.get(slug=slug)


def explicit(slug):
    return OfferChoice.explicit(slug)


def test_deluxe_four_nights_is_289(catalogue):
    q = quote(catalogue, "classic-room", nights=4)
    assert q.offer.slug == "stay-longer"
    assert (q.price.subtotal, q.price.discount, q.price.total) == (
        Decimal("340.000"),
        Decimal("51.000"),
        Decimal("289.000"),
    )
    assert str(q.price.total) == "289.000"
    assert q.is_bookable


@pytest.mark.parametrize(
    "rate, nights, pct, discount, total",
    [
        ("85.005", 1, "10", "8.501", "76.504"),  # 8.5005 rounds up
        ("0.010", 1, "15", "0.002", "0.008"),  # 0.0015 rounds up
        ("85.000", 1, None, "0.000", "85.000"),
        ("100.000", 3, "100", "300.000", "0.000"),
    ],
)
def test_discount_rounds_half_up(rate, nights, pct, discount, total):
    price = price_stay(Decimal(rate), nights, Decimal(pct) if pct else None)
    assert (str(price.discount), str(price.total)) == (discount, total)


def test_a_stay_needs_a_night():
    with pytest.raises(ValueError):
        price_stay(Decimal("85"), 0)


@pytest.mark.parametrize("days_ahead, eligible", [(13, False), (14, True)])
def test_book_early_needs_14_days(catalogue, days_ahead, eligible):
    q = quote(catalogue, "classic-room", explicit("book-early"), days_ahead=days_ahead)
    assert (q.offer is not None) is eligible
    assert q.offer_problems == (() if eligible else ("advance_days",))
    assert q.price.total == Decimal("76.500" if eligible else "85.000")


@pytest.mark.parametrize("nights, eligible", [(3, False), (4, True)])
def test_stay_longer_needs_four_nights(catalogue, nights, eligible):
    q = quote(catalogue, "classic-room", explicit("stay-longer"), nights=nights)
    assert (q.offer is not None) is eligible
    assert q.offer_problems == (() if eligible else ("minimum_nights",))


@pytest.mark.parametrize(
    "slug, eligible", [("classic-room", False), ("premium-room", False), ("alma-suite", True)]
)
def test_suite_escape_is_for_the_suite_only(catalogue, slug, eligible):
    q = quote(catalogue, slug, explicit("suite-escape"))
    assert (q.offer is not None) is eligible
    assert q.offer_problems == (() if eligible else ("room_type",))


def test_best_offer_is_the_largest_discount_and_only_one_applies(catalogue):
    q = quote(catalogue, "alma-suite", days_ahead=20, nights=4)
    assert [o.slug for o in q.eligible_offers] == ["stay-longer", "suite-escape", "book-early"]
    assert q.offer.slug == "stay-longer"
    assert q.price.discount == Decimal("108.000")  # 15% of 720, not 15 + 10 + 10


def test_equal_discounts_break_by_priority_then_id(catalogue):
    q = quote(catalogue, "alma-suite", days_ahead=20)
    assert q.offer.slug == "suite-escape"  # priority 1 beats Book Early's 3

    Offer.objects.filter(slug="book-early").update(priority=1)
    q = quote(catalogue, "alma-suite", days_ahead=20)
    assert q.offer.pk == min(offer("suite-escape").pk, offer("book-early").pk)


def test_explicit_eligible_offer_beats_a_better_one(catalogue):
    q = quote(catalogue, "alma-suite", explicit("book-early"), days_ahead=20, nights=4)
    assert q.offer.slug == "book-early" and q.price.discount == Decimal("72.000")


def test_no_offer_choice_is_kept(catalogue):
    q = quote(catalogue, "classic-room", NO_OFFER, days_ahead=20, nights=4)
    assert q.offer is None and q.is_bookable
    assert q.price.total == Decimal("340.000") and len(q.eligible_offers) == 2


def test_ineligible_explicit_offer_is_never_swapped(catalogue):
    q = quote(catalogue, "classic-room", explicit("book-early"), days_ahead=1, nights=4)
    assert q.offer is None and q.requested_offer.slug == "book-early"
    assert q.price.total == Decimal("340.000")
    assert [o.slug for o in q.eligible_offers] == ["stay-longer"]
    assert not q.is_bookable  # the guest must change dates or continue without it

    recovered = quote(catalogue, "classic-room", NO_OFFER, days_ahead=1, nights=4)
    assert recovered.is_bookable


@pytest.mark.parametrize(
    "changes, problem",
    [
        ({"is_active": False}, "unavailable"),
        ({"valid_until": TODAY - timedelta(days=1)}, "expired"),
        ({"valid_from": TODAY + timedelta(days=1)}, "not_yet_valid"),
    ],
)
def test_disabled_and_out_of_window_offers_are_rejected(catalogue, changes, problem):
    Offer.objects.filter(slug="stay-longer").update(**changes)
    chosen = quote(catalogue, "classic-room", explicit("stay-longer"), nights=4)
    assert chosen.offer is None and chosen.offer_problems == (problem,)
    assert quote(catalogue, "classic-room", nights=4).offer is None
    assert "stay-longer" not in [o.slug for o in current_offers(TODAY)]


def test_validity_is_the_booking_date_inclusive(catalogue):
    Offer.objects.filter(slug="stay-longer").update(valid_from=TODAY, valid_until=TODAY)
    q = quote(catalogue, "classic-room", days_ahead=200, nights=4)
    assert "stay-longer" in [o.slug for o in q.eligible_offers]
    assert "stay-longer" in [o.slug for o in current_offers(TODAY)]


def test_unknown_offer_is_reported(catalogue):
    q = quote(catalogue, "classic-room", explicit("made-up"), nights=4)
    assert q.offer is None and q.offer_problems == ("unavailable",) and not q.is_bookable


def test_every_failed_condition_is_explained_in_both_languages(catalogue):
    Offer.objects.filter(slug="suite-escape").update(minimum_nights=2, advance_days=7)
    suite_escape = offer("suite-escape")
    failed = ineligibility(suite_escape, catalogue["classic-room"], stay(), today=TODAY)
    assert failed == ("room_type", "minimum_nights", "advance_days")

    english = [problem_message(p, suite_escape) for p in failed]
    with translation.override("ar"):
        arabic = [problem_message(p, suite_escape) for p in failed]
    assert english[1] == "Minimum nights for this offer: 2."
    assert arabic[1] == "الحد الأدنى لليالي لهذا العرض: 2."
    assert all(a != e for a, e in zip(arabic, english, strict=True))


def test_offer_narrows_the_room_types(catalogue):
    everything = RoomType.objects.all()
    assert room_types_for_offer(offer("book-early"), everything).count() == 3
    assert [t.slug for t in room_types_for_offer(offer("suite-escape"), everything)] == [
        "alma-suite"
    ]


def test_quote_reads_the_current_rate_and_rechecks_dates(catalogue):
    deluxe = catalogue["classic-room"]
    saved = stay(days_ahead=0)
    deluxe.nightly_price = Decimal("90.000")
    deluxe.save()
    assert build_quote(deluxe, saved, today=TODAY).price.total == Decimal("90.000")

    with pytest.raises(ValidationError):
        build_quote(deluxe, saved, today=TODAY + timedelta(days=1))


def test_quote_reports_capacity_and_availability(catalogue):
    q = quote(catalogue, "classic-room", guests=3)
    assert q.room_problem == "capacity" and not q.is_bookable

    catalogue["classic-room"].rooms.update(is_active=False)
    assert quote(catalogue, "classic-room").room_problem == "unavailable"


@pytest.mark.parametrize("args", [("explicit", None), ("auto", "stay-longer"), ("best", None)])
def test_offer_choice_must_be_consistent(args):
    with pytest.raises(ValueError):
        OfferChoice(*args)
