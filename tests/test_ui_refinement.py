"""The server side of UI refinement 02: what the refined guest pages are built from."""

import pytest
from django.core.management import call_command

from apps.accounts.forms import RegisterForm
from apps.accounts.phone import clean_phone
from apps.bookings.models import BookingStatus
from apps.rooms.models import Room, RoomType
from apps.rooms.stay import validate_stay
from tests.stored import stored

pytestmark = pytest.mark.django_db


@pytest.fixture
def rooms():
    call_command("seed_demo", verbosity=0)
    return list(Room.objects.filter(room_type=RoomType.objects.first()))


def html(client, address, language="en"):
    client.cookies["django_language"] = language
    return client.get(address).content.decode()


def test_brand_and_language_toggle(client, rooms):
    english, arabic = html(client, "/rooms/"), html(client, "/rooms/", "ar")
    assert ">ALMA</span>" in english and ">ألمى</span>" in arabic
    # Only the other language is a submit button; the current one is marked.
    assert 'name="language" value="ar"' in english and 'name="language" value="en"' not in english
    assert 'name="language" value="en"' in arabic and 'name="language" value="ar"' not in arabic
    assert 'lang="en" aria-current="true"' in english
    assert 'lang="ar" aria-current="true"' in arabic


@pytest.mark.parametrize(
    "language, names",
    [
        ("en", ("Classic Room", "Premium Room", "ALMA Suite")),
        ("ar", ("غرفة كلاسيك", "غرفة بريميوم", "جناح ألمى")),
    ],
)
def test_room_type_names(client, rooms, language, names):
    page = html(client, "/rooms/", language)
    assert all(name in page for name in names)
    # The web addresses did not change.
    assert 'href="/rooms/classic-room/' in page and 'href="/rooms/premium-room/' in page


def test_footer_uses_the_configured_contacts(client, rooms):
    page = html(client, "/rooms/")
    assert 'href="tel:+' in page and 'href="mailto:' in page


def test_bookings_show_a_photo_and_a_status_badge(client, user, rooms):
    stored(user, rooms[0], 5)
    stored(user, rooms[1], 9, status=BookingStatus.CANCELLED)
    client.force_login(user)
    upcoming = html(client, "/my-bookings/")
    assert "badge-confirmed" in upcoming and "/media/rooms/" in upcoming
    assert "badge-cancelled" in html(client, "/my-bookings/?tab=cancelled")


@pytest.mark.parametrize("tab", ["upcoming", "past", "cancelled"])
def test_empty_tabs(client, user, rooms, tab):
    client.force_login(user)
    page = html(client, f"/my-bookings/?tab={tab}")
    assert "empty-state" in page
    assert ("Explore Rooms" in page) == (tab != "cancelled")


def test_error_codes_name_only_checks_the_page_can_repeat():
    """app.js clears a message by these codes; any other message waits for the server."""
    form = RegisterForm({"password1": "Long-pass-123", "password2": "different"})
    assert not form.is_valid()
    assert form.errors.as_data()["password2"][0].code == "password_mismatch"
    with pytest.raises(Exception) as phone:
        clean_phone("12")
    assert phone.value.code == "phone"
    today = validate_stay.__globals__["hotel_today"]()
    with pytest.raises(Exception) as stay:
        validate_stay(today, today, 2)
    assert stay.value.error_dict["check_out"][0].code == "order"


EXPERIENCES = {
    "en": (
        "Thoughtfully curated spaces to make every moment of your stay exceptional.",
        ["Signature Restaurant", "Spa &amp; Bath", "ALMA Lounge"],
        "Photo of ",
    ),
    "ar": (
        "مساحات صُممت بعناية لتجعل كل لحظة من إقامتك استثنائية.",
        ["مطعم ألمى", "السبا والحمّام", "لاونج ألمى"],
        "صورة ",
    ),
}


@pytest.mark.parametrize("language", ["en", "ar"])
def test_home_experience_section(client, rooms, language):
    subtitle, titles, prefix = EXPERIENCES[language]
    page = html(client, "/", language)
    section = page[page.index('aria-labelledby="experience-title"') :]
    section = section[: section.index("</section>")]
    assert subtitle in section
    # One localized description per photograph, in the approved order.
    places = [section.index(f'alt="{prefix}{title}"') for title in titles]
    assert places == sorted(places)
    photos = ("experience-restaurant", "experience-spa-bath", "experience-lounge")
    assert all(f"{name}-sm.webp 640w" in section for name in photos)
    # Information only: nothing to press.
    assert "<a " not in section and "<button" not in section


@pytest.mark.parametrize(
    "old, new", [("deluxe-room", "classic-room"), ("executive-room", "premium-room")]
)
@pytest.mark.parametrize("page", ["", "stay/"])
def test_old_room_addresses_redirect(client, rooms, old, new, page):
    response = client.get(f"/rooms/{old}/{page}?from=search")
    assert response.status_code == 301
    assert response.url == f"/rooms/{new}/{page}?from=search"
    assert client.get(response.url).status_code == 200
