from datetime import date
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.accounts.models import User
from apps.bookings.models import Booking
from apps.rooms.models import Room, RoomType


@pytest.fixture(autouse=True)
def _test_settings(settings, tmp_path):
    # Seeded photos go to a throwaway folder, never the developer's media/.
    settings.MEDIA_ROOT = tmp_path / "media"
    # Plain HTTP test client, and no collectstatic manifest, whatever .env says.
    settings.SECURE_SSL_REDIRECT = False
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }


@pytest.fixture
def user(db):
    return User.objects.create_user("guest@example.test", "x-Long-pass-123", full_name="Test Guest")


@pytest.fixture
def room_type(db):
    return RoomType.objects.create(
        slug="test-type",
        name_en="Test",
        name_ar="اختبار",
        description_en="d",
        description_ar="d",
        bed_en="b",
        bed_ar="b",
        view_en="v",
        view_ar="v",
        nightly_price=Decimal("85.000"),
        max_guests=2,
        area_sqm=30,
    )


@pytest.fixture
def room(room_type):
    return Room.objects.create(room_number="901", room_type=room_type)


@pytest.fixture
def make_booking(user, room):
    """Insert a booking row directly, bypassing services, to exercise database constraints."""
    counter = iter(range(1000))

    def make(check_in=date(2030, 1, 10), check_out=date(2030, 1, 14), **overrides):
        n = next(counter)
        fields = dict(
            reference=f"T-{n}",
            idempotency_key=f"key-{n}",
            request_fingerprint="f" * 64,
            user=user,
            room=room,
            room_type=room.room_type,
            check_in=check_in,
            check_out=check_out,
            guests_count=2,
            guest_name="Test Guest",
            guest_email=user.email,
            guest_phone="+962700000000",
            room_name_en="Test",
            room_name_ar="اختبار",
            bed_en="b",
            bed_ar="b",
            area_sqm=30,
            nightly_rate=Decimal("85.000"),
            subtotal=Decimal("340.000"),
            discount_amount=Decimal("51.000"),
            total=Decimal("289.000"),
            terms_accepted_at=timezone.now(),
            terms_version=1,
            language="en",
        )
        return Booking.objects.create(**{**fields, **overrides})

    return make


@pytest.fixture
def catalogue(db, monkeypatch):
    """Seed data: 3 room types, 19 rooms, 3 offers. Returns the room types by slug."""
    monkeypatch.setenv("HOTEL_PHONE", "+962 0 0000 0000")
    monkeypatch.setenv("HOTEL_EMAIL", "hotel@example.test")
    monkeypatch.setenv("HOTEL_MAP_URL", "https://example.test/map")
    call_command("seed_demo", verbosity=0)
    return {t.slug: t for t in RoomType.objects.all()}
