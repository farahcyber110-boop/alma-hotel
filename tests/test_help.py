"""Help & Contact, the policy pages and the hotel settings behind them."""

import pytest

from apps.accounts.models import User
from apps.core.models import HotelProfile

pytestmark = pytest.mark.django_db


def page(response):
    assert response.status_code == 200
    return response.content.decode()


def test_help_uses_the_hotel_settings_for_direct_links(client, catalogue):
    HotelProfile.objects.update(
        phone="+962 7 1111 2222", email="desk@example.test", location_url="https://example.test/m"
    )
    html = page(client.get("/help/"))
    assert 'href="tel:+962711112222"' in html and "+962 7 1111 2222" in html
    assert 'href="mailto:desk@example.test"' in html
    assert 'href="https://example.test/m" target="_blank" rel="noopener noreferrer"' in html
    assert html.count("<details") - html.count('<details class="lang">') == 4  # the FAQ
    # Only the search and language forms of a normal page: no contact form.
    assert "<textarea" not in html and "iframe" not in html
    for wording in ("check-in time", "opening hours", "reception"):
        assert wording not in html.lower()


def test_policies_follow_the_language(client, catalogue):
    assert "Demo terms for a fictional hotel project." in page(client.get("/terms/"))
    assert "Privacy Policy" in page(client.get("/privacy/"))
    client.cookies["django_language"] = "ar"
    html = page(client.get("/terms/"))
    assert "الشروط والأحكام" in html and "Demo terms" not in html
    assert "تظهر تفاصيل حجزك" in page(client.get("/privacy/"))


def test_help_works_before_the_hotel_is_set_up(client):
    assert "Contact details are not available yet." in page(client.get("/help/"))
    assert client.get("/terms/").status_code == 404


def test_only_superusers_edit_hotel_settings_and_new_terms_get_a_version(client, catalogue):
    staff = User.objects.create_user("s@example.test", "x-Long-pass-123", full_name="S")
    User.objects.filter(pk=staff.pk).update(is_staff=True)
    client.force_login(User.objects.get(pk=staff.pk))
    url = "/admin/core/hotelprofile/1/change/"
    assert client.get(url).status_code == 403

    client.force_login(
        User.objects.create_superuser("a@example.test", "x-Long-pass-123", full_name="A")
    )
    form = client.get(url).context["adminform"].form
    data = {name: form.initial[name] for name in form.fields}

    assert client.post(url, data | {"phone": "+962 7 3333 4444"}).status_code == 302
    assert HotelProfile.objects.get().terms_version == 1
    assert client.post(url, data | {"terms_en": "New wording."}).status_code == 302
    assert HotelProfile.objects.get().terms_version == 2
    assert client.get("/admin/core/hotelprofile/add/").status_code == 403
    assert client.post("/admin/core/hotelprofile/1/delete/", {"post": "yes"}).status_code == 403
