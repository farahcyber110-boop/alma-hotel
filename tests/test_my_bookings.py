"""My Bookings and Booking Details."""

import re

import pytest

from apps.accounts.models import User
from apps.bookings import lifecycle
from apps.bookings.models import BookingStatus
from apps.bookings.my_stays import tab_bookings
from apps.rooms.models import Room

from .booking_helpers import make_profile
from .stored import make_staff, make_super, stored

pytestmark = pytest.mark.django_db


def page(response):
    assert response.status_code == 200
    return response.content.decode()


@pytest.fixture
def rooms(room_type):
    make_profile()
    return [Room.objects.create(room_number=str(n), room_type=room_type) for n in range(801, 809)]


def test_every_booking_is_in_exactly_one_tab(user, rooms):
    status = BookingStatus
    made = {
        "future": stored(user, rooms[0], 10),
        "arrives today": stored(user, rooms[1], 0),
        "current": stored(user, rooms[2], -1, nights=3, status=status.CHECKED_IN),
        "leaves today": stored(user, rooms[3], -2),
        "no-show": stored(user, rooms[4], -10),
        "early check-out": stored(user, rooms[5], -1, nights=4, status=status.CHECKED_OUT),
        "cancelled": stored(user, rooms[6], 10, status=status.CANCELLED),
    }
    names = {b.pk: name for name, b in made.items()}
    tabs = {
        tab: [names[b.pk] for b in tab_bookings(user, tab)]
        for tab in ("upcoming", "past", "cancelled")
    }
    assert tabs == {
        "upcoming": ["current", "arrives today", "future"],
        "past": ["early check-out", "leaves today", "no-show"],
        "cancelled": ["cancelled"],
    }


@pytest.mark.parametrize(
    "tab, message",
    [
        ("", "You have no upcoming stays."),
        ("past", "You have no past stays yet."),
        ("cancelled", "You have no cancelled bookings."),
    ],
)
def test_empty_tabs(client, user, tab, message):
    client.force_login(user)
    html = page(client.get("/my-bookings/", {"tab": tab}))
    assert message in html and ('href="/rooms/"' in html)


def test_only_your_own_bookings(client, user, rooms):
    other = User.objects.create_user("o@example.test", "x-Long-pass-123", full_name="O")
    mine, theirs = stored(user, rooms[0], 5), stored(other, rooms[1], 5)
    assert client.get("/my-bookings/").url == "/login/?next=/my-bookings/"
    url = f"/my-bookings/{theirs.reference}/"
    assert client.get(url).url == f"/login/?next={url}"

    client.force_login(user)
    html = page(client.get("/my-bookings/"))
    assert mine.reference in html and theirs.reference not in html
    assert client.get(url).status_code == 404
    for stranger in (make_staff(), make_super()):
        client.force_login(stranger)
        assert client.get(f"/my-bookings/{mine.reference}/").status_code == 404


def test_details_show_what_was_sold_and_offer_sharing(client, user, rooms):
    booking = stored(user, rooms[0], 5)
    User.objects.filter(pk=user.pk).update(full_name="Renamed", phone="+962 1 111 1111")
    client.force_login(user)
    html = page(client.get(f"/my-bookings/{booking.reference}/"))
    assert "Snapshot Name" in html and "Renamed" not in html
    assert "170.000 JOD" in html and "Total due at hotel" in html
    assert f"/confirmation/{booking.reference}/pdf/" in html
    assert 'href="tel:+962000000000"' in html and 'href="/terms/"' in html
    # No way to change or cancel it.
    assert not re.search(r"<form[^>]+action=\"/(my-bookings|confirmation)", html)
    assert "Cancel booking" not in html


def test_a_staff_cancellation_shows_on_refresh_and_stops_sharing(client, user, rooms):
    booking = stored(user, rooms[0], 5, online=True)
    client.force_login(user)
    confirmation = f"/confirmation/{booking.reference}/"
    assert "Share Confirmation" in page(client.get(confirmation))

    lifecycle.cancel(booking.pk, make_staff(), "r")

    assert client.get(confirmation).url == f"/my-bookings/{booking.reference}/"
    assert client.get(f"{confirmation}pdf/").status_code == 404
    html = page(client.get(f"/my-bookings/{booking.reference}/"))
    assert "It is no longer a valid confirmation." in html and "Refunded (demo)" in html
    assert "Share Confirmation" not in html and "/pdf/" not in html
    assert booking.reference in page(client.get("/my-bookings/?tab=cancelled"))
    assert booking.reference not in page(client.get("/my-bookings/"))


def test_arabic(client, user, rooms):
    booking = stored(user, rooms[0], 5)
    client.force_login(user)
    client.cookies["django_language"] = "ar"
    for url in ("/my-bookings/", f"/my-bookings/{booking.reference}/"):
        html = page(client.get(url))
        assert '<html lang="ar" dir="rtl">' in html
        for english in ("Upcoming", "View Details", "Booking Details", "Contact Hotel", "Total"):
            assert not re.search(rf">\s*{english}[^<]*<", html), english
