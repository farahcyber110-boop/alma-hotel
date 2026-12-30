"""Discovery pages and the three ways into a quote, as an anonymous guest."""

import re
from datetime import timedelta

import pytest
from django.test import Client

from apps.bookings import draft
from apps.bookings.models import Booking
from apps.core.dates import hotel_today
from apps.offers.models import Offer
from apps.offers.services import AUTO, NO_OFFER, OfferChoice

pytestmark = pytest.mark.django_db

PAGES = [
    "/",
    "/rooms/",
    "/rooms/classic-room/",
    "/rooms/classic-room/stay/",
    "/offers/",
    "/offers/suite-escape/",
    "/help/",
    "/terms/",
    "/privacy/",
    "/login/",
    "/register/",
    "/password-reset/",
]


def dates(ahead=5, nights=4, guests=2):
    check_in = hotel_today() + timedelta(days=ahead)
    return {
        "check_in": check_in.isoformat(),
        "check_out": (check_in + timedelta(days=nights)).isoformat(),
        "guests": str(guests),
    }


def html(response):
    assert response.status_code == 200
    return response.content.decode()


def links(page):
    return set(re.findall(r'<a[^>]+href="([^"]+)"', page))


def room_links(page):
    return {m for m in re.findall(r'href="/rooms/([a-z-]+)/(?:\?[^"]*)?"', page)}


def check_stay(client, slug, **kwargs):
    url = f"/rooms/{slug}/stay/"
    response = client.post(url, dates(**kwargs))
    assert response.status_code == 302
    return html(client.get(response.url))


@pytest.mark.parametrize("path", PAGES)
@pytest.mark.parametrize("language", ["en", "ar"])
def test_pages_render_with_working_links_only(client, catalogue, path, language):
    client.cookies["django_language"] = language
    page = html(client.get(path))
    assert f'<html lang="{language}" dir="{"rtl" if language == "ar" else "ltr"}">' in page
    for url in links(page) - {"#main", "#id_check_in"}:
        if url.startswith(("tel:", "mailto:", "https://")):  # leaves the site
            continue
        assert client.get(url.replace("&amp;", "&"), follow=True).status_code == 200, url
    if language == "ar":
        for english in ("Check Availability", "View Details", "per night", "Offer terms"):
            assert english not in page


def test_home_proposes_tonight_for_two_and_lists_the_catalogue(client, catalogue):
    page = html(client.get("/"))
    today = hotel_today()
    assert f'name="check_in" value="{today}"' in page
    assert f'name="check_out" value="{today + timedelta(days=1)}"' in page
    assert '<option value="2" selected>' in page
    assert room_links(page) == {"classic-room", "premium-room", "alma-suite"}
    for text in ("Book Early &amp; Save", "Stay Longer", "Suite Escape", "Signature Restaurant"):
        assert text in page


def test_home_search_shows_errors_inline(client, catalogue):
    query = dates() | {"check_out": hotel_today().isoformat(), "search": "1"}
    page = html(client.get("/", query))
    assert "Check-out must be after check-in." in page and 'aria-invalid="true"' in page
    assert draft.load(client.session).stay is None


def test_home_search_saves_the_stay_and_resets_an_explicit_offer(client, catalogue):
    client.get("/rooms/", {"offer": "stay-longer"})
    response = client.get("/", dates(guests=4) | {"search": "1"})
    assert response.status_code == 302 and response.url.startswith("/rooms/?check_in=")
    saved = draft.load(client.session)
    assert saved.stay.guests == 4 and saved.offer == AUTO
    page = html(client.get(response.url))
    assert "Available Rooms" in page and "4 nights" in page
    assert room_links(page) == {"alma-suite"}


def test_browse_shows_every_type_without_date_controls(client, catalogue):
    page = html(client.get("/rooms/"))
    assert room_links(page) == {"classic-room", "premium-room", "alma-suite"}
    assert 'type="date"' not in page and "85.000 JOD" in page


def test_search_with_no_room_and_with_bad_dates(client, catalogue):
    for room_type in catalogue.values():
        room_type.rooms.update(is_active=False)
    page = html(client.get("/rooms/", dates()))
    assert "No rooms available" in page and not room_links(page)

    page = html(client.get("/rooms/", {"check_in": "soon", "check_out": "", "guests": "9"}))
    assert 'aria-invalid="true"' in page and not room_links(page)
    assert "No rooms available" not in page


def test_offer_mode_lists_only_eligible_types_and_bare_rooms_clears_it(client, catalogue):
    page = html(client.get("/rooms/", {"offer": "suite-escape"}))
    assert room_links(page) == {"alma-suite"}
    assert "The discount is confirmed once your dates are checked." in page
    assert draft.load(client.session).offer == OfferChoice.explicit("suite-escape")

    client.get("/rooms/")
    assert draft.load(client.session).offer == AUTO

    page = html(client.get("/rooms/", {"offer": "made-up"}))
    assert "This offer is no longer available." in page and len(room_links(page)) == 3


def test_detail_has_a_gallery_and_no_date_form(client, catalogue):
    page = html(client.get("/rooms/classic-room/"))
    assert page.count("data-slide=") == 3
    assert "deluxe-01-sm.webp 640w" in page
    assert 'type="date"' not in page and "Select Dates" in page
    assert 'href="/rooms/"' in page

    catalogue["classic-room"].rooms.all().delete()
    catalogue["classic-room"].is_active = False
    catalogue["classic-room"].save()
    assert client.get("/rooms/classic-room/").status_code == 404
    assert client.get("/rooms/classic-room/stay/").status_code == 404


def test_search_first_reaches_a_quote_without_typing_dates_again(client, catalogue):
    search = client.get("/", dates() | {"search": "1"})
    results = html(client.get(search.url))
    assert 'href="/rooms/classic-room/?from=search"' in results

    detail = html(client.get("/rooms/classic-room/?from=search"))
    assert "Review Your Stay" in detail
    assert 'href="/rooms/classic-room/stay/?from=search"' in detail
    assert 'href="/rooms/?check_in=' in detail  # back to the same results

    page = html(client.get("/rooms/classic-room/stay/?from=search"))
    for amount in ("340.000 JOD", "51.000 JOD", "289.000 JOD"):
        assert amount in page
    assert f'name="check_in" value="{dates()["check_in"]}"' in page


def test_browse_first_reaches_a_quote_and_books_nothing(client, catalogue):
    before = html(client.get("/rooms/premium-room/stay/"))
    assert "Your Stay Summary" not in before

    page = check_stay(client, "premium-room", nights=2)
    assert "240.000 JOD" in page and "Room available" in page
    assert 'href="/checkout/"' in page
    assert Booking.objects.count() == 0


def test_offer_first_goes_to_the_suite_and_keeps_the_offer(client, catalogue):
    offers = html(client.get("/offers/"))
    assert 'href="/rooms/alma-suite/?offer=suite-escape"' in offers
    assert 'href="/rooms/?offer=stay-longer"' in offers
    assert 'href="/rooms/?offer=book-early"' in offers

    client.get("/rooms/alma-suite/?offer=suite-escape")
    page = check_stay(client, "alma-suite", nights=4)
    # The chosen 10% stays although Stay Longer would give 15%.
    assert "648.000 JOD" in page
    assert re.search(r'value="suite-escape"\s+checked', page)


def test_offer_choice_changes_only_through_a_valid_post(client, catalogue):
    check_stay(client, "classic-room")
    url = "/rooms/classic-room/stay/"

    client.post(url, {"action": "offer", "offer": "none", "total": "1.000"})
    assert draft.load(client.session).offer == NO_OFFER
    page = html(client.get(url))
    assert "340.000 JOD" in page and "289.000" not in page and "1.000 JOD" not in page

    client.post(url, {"action": "offer", "offer": "made-up"})
    assert draft.load(client.session).offer == NO_OFFER


def test_ineligible_offer_is_explained_and_can_be_dropped(client, catalogue):
    client.get("/rooms/classic-room/?offer=book-early")
    page = check_stay(client, "classic-room", ahead=1, nights=1)
    assert "Book Early &amp; Save does not apply to this stay." in page
    assert "Days needed between booking and arrival: 14." in page
    assert "Continue without offer" in page and "Book Now" not in page

    client.post("/rooms/classic-room/stay/", {"action": "offer", "offer": "none"})
    assert "Book Now" in html(client.get("/rooms/classic-room/stay/"))


def test_capacity_and_unavailable_states_offer_a_way_out(client, catalogue):
    page = check_stay(client, "classic-room", guests=3)
    assert "This room holds up to 2 guests." in page and "Book Now" not in page
    assert 'href="/rooms/premium-room/stay/"' in page

    catalogue["classic-room"].rooms.update(is_active=False)
    page = check_stay(client, "classic-room")
    assert "This room is not available for these dates." in page
    assert "Change Dates" in page and 'href="/rooms/alma-suite/stay/"' in page
    assert "Your Stay Summary" not in page


def test_invalid_stay_is_shown_inline(client, catalogue):
    url = "/rooms/classic-room/stay/"
    page = html(client.post(url, dates() | {"check_in": "2000-01-01"}))
    assert "Check-in cannot be in the past." in page
    assert "Your Stay Summary" not in page and draft.load(client.session).stay is None


def test_unsent_values_prefill_without_quoting_stale_dates(client, catalogue):
    check_stay(client, "classic-room")
    other = dates(ahead=30)
    page = html(client.get("/rooms/classic-room/stay/", other))
    assert f'name="check_in" value="{other["check_in"]}"' in page
    assert "Your Stay Summary" not in page
    assert draft.load(client.session).stay.check_in.isoformat() == dates()["check_in"]


def test_stay_posts_need_csrf(catalogue):
    strict = Client(enforce_csrf_checks=True)
    assert strict.post("/rooms/classic-room/stay/", dates()).status_code == 403


def test_offer_detail_lists_terms_and_hides_ended_offers(client, catalogue):
    page = html(client.get("/offers/suite-escape/"))
    assert "Applies only to: ALMA Suite." in page
    assert "Valid with Pay at Hotel and Online Payment (Demo), at the same price." in page

    Offer.objects.filter(slug="suite-escape").update(valid_until=hotel_today() - timedelta(days=1))
    assert client.get("/offers/suite-escape/").status_code == 404
    assert "Suite Escape" not in html(client.get("/offers/"))
