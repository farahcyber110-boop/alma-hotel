"""The themed admin: a sidebar that shows only what the account may open, and no new routes."""

import re

import pytest
from django.contrib import admin
from django.test import RequestFactory

from apps.core.admin_theme import WORKFLOWS, navigation
from apps.offers.models import Offer

from .stored import make_staff, make_super

pytestmark = pytest.mark.django_db
PRIVATE = ["/admin/core/hotelprofile/", "/admin/accounts/user/", "/admin/auth/group/"]


def links(person):
    request = RequestFactory().get("/admin/")
    request.user = person
    return [str(item["link"]) for group in navigation(request) for item in group["items"]]


def test_every_registered_list_has_a_place_in_the_sidebar():
    placed = {label for _title, entries in WORKFLOWS for label, _icon in entries}
    assert placed == {model._meta.label_lower for model in admin.site._registry}


def test_staff_are_shown_only_what_they_may_open(client):
    desk = make_staff()
    client.force_login(desk)
    shown = links(desk)
    assert "/admin/bookings/booking/" in shown and "/admin/accounts/guest/" in shown
    html = client.get("/admin/").content.decode()
    for address in PRIVATE:
        assert address not in shown and address not in html
        assert client.get(address).status_code == 403
    for address in shown:
        assert client.get(address).status_code == 200, address


def test_the_super_admin_is_shown_every_list():
    assert set(PRIVATE) <= set(links(make_super()))


def test_the_theme_search_address_is_not_offered(client):
    client.force_login(make_super())
    assert client.get("/admin/search/?s=book").status_code == 404


@pytest.mark.parametrize(
    "address",
    ["/admin/", "/admin/bookings/booking/", "/admin/rooms/roomblock/add/", "/admin/login/"],
)
def test_admin_pages_still_refuse_frames(client, address):
    client.force_login(make_super())
    response = client.get(address, follow=True)
    assert response.headers["X-Frame-Options"] == "DENY"


def test_a_pop_up_form_may_sit_in_a_frame_of_this_site(client):
    client.force_login(make_super())
    response = client.get("/admin/rooms/amenity/add/?_popup=1")
    assert response.headers["X-Frame-Options"] == "SAMEORIGIN"


def test_the_sidebar_and_theme_texts_are_in_arabic(client):
    client.force_login(make_super())
    client.cookies["django_language"] = "ar"
    html = client.get("/admin/bookings/booking/").content.decode()
    assert 'dir="rtl"' in html and "مكتب الاستقبال" in html and "اكتب للبحث" in html
    assert "Front desk" not in html and "Type to search" not in html


def test_the_accessibility_script_is_loaded(client):
    client.force_login(make_super())
    assert "admin-a11y" in client.get("/admin/").content.decode()


def test_the_related_record_menu_opens_from_a_named_button(client):
    client.force_login(make_super())
    client.cookies["django_language"] = "ar"
    html = client.get("/admin/rooms/room/add/").content.decode()
    button = re.search(r'<button[^>]*aria-expanded="openRelatedWidgetWrapper"[^>]*>', html)
    assert button and 'aria-label="خيارات ' in button.group(0)


def test_a_photo_download_link_has_a_name(client, catalogue):
    offer = Offer.objects.first()
    Offer.objects.filter(pk=offer.pk).update(image="offers/sample.webp")
    client.force_login(make_super())
    html = client.get(f"/admin/offers/offer/{offer.pk}/change/").content.decode()
    link = re.search(r'<a href="/media/offers/sample.webp" class="border-e[^>]*>', html)
    assert link and "aria-label=" in link.group(0)


@pytest.mark.parametrize(
    "address, name",
    [("/admin/", "Overview"), ("/admin/bookings/booking/", "Search")],
)
def test_icon_only_controls_carry_their_name_in_text(client, address, name):
    client.force_login(make_super())
    assert f'<span class="sr-only">{name}</span>' in client.get(address).content.decode()


def test_a_long_address_cut_short_in_the_sidebar_is_offered_in_full(client):
    boss = make_super("a-rather-long-staff-address@example.test")
    client.force_login(boss)
    assert f'title="{boss.email}"' in client.get("/admin/").content.decode()
