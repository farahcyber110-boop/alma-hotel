import re
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from django.conf import settings
from django.core.management import call_command
from django.utils import timezone

from apps.accounts.models import User
from apps.core.dates import hotel_today
from apps.core.money import format_jod, quantize_jod

pytestmark = pytest.mark.django_db


def test_english_is_the_default_even_for_an_arabic_browser(client):
    response = client.get("/", headers={"accept-language": "ar"})
    html = response.content.decode()
    assert response.status_code == 200
    assert '<html lang="en" dir="ltr">' in html
    assert "A Stay to remember" in html
    assert "Where peaceful stays become unforgettable memories in Amman." in html


def test_language_switch_is_a_post_that_turns_on_arabic_rtl(client):
    response = client.post("/i18n/setlang/", {"language": "ar", "next": "/"})
    assert response.status_code == 302 and response.url == "/"
    html = client.get("/").content.decode()
    assert '<html lang="ar" dir="rtl">' in html
    assert "إقامة تبقى في الذاكرة" in html


def test_language_switch_refuses_external_redirect(client):
    response = client.post("/i18n/setlang/", {"language": "ar", "next": "https://evil.test/"})
    assert response.url == "/"


def test_language_switch_needs_csrf(db):
    from django.test import Client

    strict = Client(enforce_csrf_checks=True)
    response = strict.post("/i18n/setlang/", {"language": "ar", "next": "/"})
    assert response.status_code == 403
    assert "Please try again" in response.content.decode()


def test_unbuilt_pages_are_not_linked(client):
    html = client.get("/").content.decode()
    links = set(re.findall(r'<a[^>]+href="([^"]+)"', html))
    assert links == {
        "/",
        "/rooms/",
        "/offers/",
        "/account/",
        "/my-bookings/",
        "/help/",
        "/terms/",
        "/privacy/",
        "#main",
    }
    assert "My Stays" in html


def test_missing_page_uses_the_branded_404(client):
    response = client.get("/nope/")
    assert response.status_code == 404
    assert "Page not found" in response.content.decode()


def test_admin_is_branded_and_closed_to_guests(client, user):
    client.force_login(user)
    assert client.get("/admin/").status_code == 302
    html = client.get("/admin/login/").content.decode()
    assert "ALMA Hotel Amman" in html and "admin-brand.css" in html


def test_only_superusers_manage_accounts(client, user):
    staff = User.objects.create_user("s@example.test", "x-Long-pass-123", full_name="S")
    User.objects.filter(pk=staff.pk).update(is_staff=True)
    client.force_login(User.objects.get(pk=staff.pk))
    assert client.get("/admin/accounts/user/").status_code == 403
    admin = User.objects.create_superuser("a@example.test", "x-Long-pass-123", full_name="A")
    client.force_login(admin)
    assert client.get("/admin/accounts/user/").status_code == 200
    assert client.get("/admin/accounts/user/add/").status_code == 200
    assert client.get(f"/admin/accounts/user/{user.pk}/change/").status_code == 200


def test_money_has_three_decimals_and_rounds_half_up():
    assert quantize_jod("0.0005") == Decimal("0.001")
    assert quantize_jod("2.3445") == Decimal("2.345")
    assert format_jod(85) == "85.000 JOD"


def test_hotel_today_follows_amman_not_utc(monkeypatch):
    monkeypatch.setattr(timezone, "now", lambda: datetime(2030, 1, 1, 22, 30, tzinfo=UTC))
    assert hotel_today() == date(2030, 1, 2)


def test_arabic_catalogue_has_no_empty_or_fuzzy_entries():
    text = (Path(settings.BASE_DIR) / "locale/ar/LC_MESSAGES/django.po").read_text("utf-8")
    entries = text.split("\n\n")[1:]
    assert entries
    for entry in entries:
        assert "#, fuzzy" not in entry, entry
        # An empty msgstr is only valid as the first line of a multi-line translation.
        assert not re.search(r'msgstr(\[\d\])? ""(?!\n")', entry), entry


def test_arabic_pdf_sample_renders(tmp_path):
    out = tmp_path / "sample.pdf"
    call_command("render_pdf_sample", str(out), verbosity=0)
    assert out.read_bytes().startswith(b"%PDF")
