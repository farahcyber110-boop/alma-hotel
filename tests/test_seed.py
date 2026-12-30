from decimal import Decimal

import pytest
from django.core.management import CommandError, call_command

from apps.bookings.models import Booking
from apps.core.models import HotelProfile
from apps.offers.models import Offer
from apps.rooms.models import Amenity, Room, RoomType

pytestmark = pytest.mark.django_db


@pytest.fixture
def contacts(monkeypatch):
    monkeypatch.setenv("HOTEL_PHONE", "+962 0 0000 0000")
    monkeypatch.setenv("HOTEL_EMAIL", "hotel@example.test")
    monkeypatch.setenv("HOTEL_MAP_URL", "https://example.test/map")


def counts():
    return [m.objects.count() for m in (HotelProfile, Amenity, RoomType, Room, Offer, Booking)]


def test_seed_is_repeatable_and_keeps_edits(contacts):
    call_command("seed_demo", verbosity=0)
    assert counts() == [1, 8, 3, 19, 3, 0]
    assert HotelProfile.objects.get().email == "hotel@example.test"

    RoomType.objects.filter(slug="classic-room").update(nightly_price=Decimal("90.000"))
    call_command("seed_demo", verbosity=0)
    assert counts() == [1, 8, 3, 19, 3, 0]
    assert RoomType.objects.get(slug="classic-room").nightly_price == Decimal("90.000")


def test_seed_matches_the_approved_catalogue(contacts):
    call_command("seed_demo", verbosity=0)
    by_type = {
        t.slug: (t.nightly_price, t.max_guests, t.rooms.count()) for t in RoomType.objects.all()
    }
    assert by_type == {
        "classic-room": (Decimal("85.000"), 2, 10),
        "premium-room": (Decimal("120.000"), 3, 6),
        "alma-suite": (Decimal("180.000"), 4, 3),
    }
    assert list(Offer.objects.values_list("slug", flat=True)) == [
        "suite-escape",
        "stay-longer",
        "book-early",
    ]
    suite = Offer.objects.get(slug="suite-escape")
    assert [t.slug for t in suite.eligible_room_types.all()] == ["alma-suite"]


def test_seed_without_contacts_writes_nothing(monkeypatch):
    monkeypatch.delenv("HOTEL_PHONE", raising=False)
    monkeypatch.delenv("HOTEL_EMAIL", raising=False)
    monkeypatch.delenv("HOTEL_MAP_URL", raising=False)
    with pytest.raises(CommandError):
        call_command("seed_demo", verbosity=0)
    assert counts() == [0, 0, 0, 0, 0, 0]
