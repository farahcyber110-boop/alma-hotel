"""Checkout, Payment, Confirmation and the PDF through the real pages."""

import re
from decimal import Decimal

import pytest
from django.test import Client
from django.utils import translation

from apps.accounts.models import User
from apps.bookings.models import Booking, BookingStatus
from apps.bookings.pdf import confirmation_pdf
from apps.bookings.presentation import confirmation_rows
from apps.core.models import HotelProfile
from apps.payments.models import Payment, PaymentAttempt
from apps.rooms.models import RoomType

from .booking_helpers import HOTEL, ONLINE, Checkout, decline_payments, stay_in, written

pytestmark = pytest.mark.django_db
STAY_URL = "/rooms/classic-room/stay/"
GUEST = {
    "guest_name": "ليلى حداد",
    "guest_email": "lina@example.test",
    "guest_phone": "+962 7 0000 0000",
    "special_requests": "",
    "accept_terms": "on",
}


@pytest.fixture
def guest(client, user, catalogue):
    client.force_login(user)
    return client


def page(response):
    assert response.status_code == 200
    return response.content.decode()


def hidden(html, name):
    return re.search(rf'name="{name}" value="([^"]*)"', html).group(1)


def choose_stay(client, **kwargs):
    stay = stay_in(**kwargs)
    client.post(
        STAY_URL,
        {"check_in": stay.check_in, "check_out": stay.check_out, "guests": stay.guests},
    )
    return stay


def review(client, **overrides):
    """Open Checkout and submit it."""
    seen = hidden(page(client.get("/checkout/")), "seen")
    return client.post("/checkout/", GUEST | {"seen": seen} | overrides)


def payment_form(client):
    html = page(client.get("/payment/"))
    return {name: hidden(html, name) for name in ("token", "attempt_id")}


def ready(client, **kwargs):
    choose_stay(client, **kwargs)
    assert review(client).url == "/payment/"
    return payment_form(client)


def set_rate(value):
    RoomType.objects.filter(slug="classic-room").update(nightly_price=Decimal(value))


# --- Getting to checkout ------------------------------------------------------


@pytest.mark.parametrize("path", ["/checkout/", "/payment/", "/confirmation/ALMA-XXXXXX/"])
def test_booking_pages_need_an_account(client, path):
    assert client.get(path).url == f"/login/?next={path}"


def test_sign_in_from_book_now_returns_to_checkout(client, user, catalogue):
    choose_stay(client)
    assert 'href="/checkout/"' in page(client.get(STAY_URL))
    html = page(client.get("/login/?next=/checkout/"))
    assert "Classic Room" in html and f'href="{STAY_URL}"' in html
    response = client.post(
        "/login/",
        {"username": user.email, "password": "x-Long-pass-123", "next": "/checkout/"},
    )
    assert response.url == "/checkout/"
    assert "Classic Room" in page(client.get("/checkout/"))


def test_incomplete_or_direct_visits_are_sent_back(guest):
    assert guest.get("/checkout/").url == "/rooms/"
    assert guest.get("/payment/").url == "/checkout/"
    guest.get(STAY_URL)  # a room, but no dates
    assert guest.get("/checkout/").url == STAY_URL
    assert "Choose a room and your dates first." in page(guest.get(STAY_URL))


def test_checkout_is_prefilled_and_validated(guest, user):
    choose_stay(guest)
    html = page(guest.get("/checkout/"))
    assert 'value="Test Guest"' in html and f'value="{user.email}"' in html
    for overrides, message in [
        ({"guest_phone": ""}, "required"),
        ({"guest_phone": "abc"}, "valid phone number"),
        ({"accept_terms": ""}, "Please accept the terms"),
        ({"special_requests": "x" * 501}, "at most 500"),
    ]:
        assert message in page(review(guest, **overrides)), overrides
    assert guest.get("/payment/").url == "/checkout/"
    # A browser's two-character new lines count once.
    assert review(guest, special_requests="a\r\n" * 250).url == "/payment/"


def test_going_back_keeps_the_details(guest):
    ready(guest)
    assert 'value="lina@example.test"' in page(guest.get("/checkout/"))


# --- The two methods, end to end ----------------------------------------------


@pytest.mark.parametrize("method, status", [(HOTEL, "unpaid"), (ONLINE, "paid")])
def test_book_from_stay_to_confirmation(guest, method, status):
    form = ready(guest, nights=4)
    html = page(guest.get("/payment/"))
    assert html.count("289.000 JOD") >= 3 and 'name="card' not in html
    response = guest.post("/payment/", form | {"method": method, "total": "1.000"})
    booking = Booking.objects.get()
    assert response.url == f"/confirmation/{booking.reference}/"
    assert booking.total == Decimal("289.000") and booking.payment.status == status
    assert booking.guest_name == "ليلى حداد" and booking.terms_version == 1

    html = page(guest.get(response.url))
    assert booking.reference in html and "Share Confirmation" in html
    assert ("Total due at hotel" in html) == (method == HOTEL)
    assert ("Paid (Demo)" in html) == (method == ONLINE)
    page(guest.get(response.url))  # a reload only reads

    # The stay is finished with; sending the old form again finds the same booking.
    assert guest.get("/checkout/").url == "/rooms/"
    assert guest.post("/payment/", form | {"method": method}).url == response.url
    assert written()[:2] == (1, 1)


def test_an_old_form_does_not_wipe_the_next_checkout(guest):
    first = ready(guest)
    guest.post("/payment/", first | {"method": HOTEL})
    second = ready(guest, days=60)
    assert second["token"] != first["token"]
    guest.post("/payment/", first | {"method": HOTEL})
    assert payment_form(guest)["attempt_id"] == second["attempt_id"]


# --- Price, offer and terms changes -------------------------------------------


def test_a_price_change_before_continuing_needs_a_second_look(guest):
    choose_stay(guest)
    seen = hidden(page(guest.get("/checkout/")), "seen")
    set_rate("95.000")
    html = page(guest.post("/checkout/", GUEST | {"seen": seen}))
    assert "Review and continue again" in html and "190.000 JOD" in html
    assert "checked" not in re.search(r'<input[^>]+name="accept_terms"[^>]*>', html).group()
    assert guest.get("/payment/").url == "/checkout/"
    assert review(guest).url == "/payment/"


def test_a_price_change_before_payment_page(guest):
    ready(guest)
    set_rate("95.000")
    assert guest.get("/payment/").url == "/checkout/"


@pytest.mark.parametrize("change", ["price", "terms"])
def test_a_change_at_the_last_moment_books_nothing(guest, change):
    form = ready(guest)
    if change == "price":
        set_rate("95.000")
    else:
        HotelProfile.objects.update(terms_version=2)
    response = guest.post("/payment/", form | {"method": ONLINE})
    assert response.url == "/checkout/" and written() == (0, 0, 0, 0)
    assert "Review and continue again" in page(guest.get("/checkout/"))
    # After accepting again there is a new token and key, and it books.
    assert review(guest).url == "/payment/"
    fresh = payment_form(guest)
    assert fresh["token"] != form["token"]
    assert guest.post("/payment/", fresh | {"method": HOTEL}).url.startswith("/confirmation/")


def test_a_room_taken_at_the_last_moment(guest):
    form = ready(guest)
    other = User.objects.create_user("o@example.test", "x-Long-pass-123", full_name="O")
    deluxe = RoomType.objects.get(slug="classic-room")
    for n in range(10):
        Checkout(other, deluxe, key=f"f{n}").confirm()
    response = guest.post("/payment/", form | {"method": HOTEL})
    assert response.url == STAY_URL
    html = page(guest.get(STAY_URL))
    assert "has just been taken" in html and "Change Dates" in html


def test_a_room_type_switched_off_at_the_last_moment(guest):
    form = ready(guest)
    RoomType.objects.filter(slug="classic-room").update(is_active=False)
    response = guest.post("/payment/", form | {"method": HOTEL})
    assert response.url == "/rooms/" and written() == (0, 0, 0, 0)
    page(guest.get(response.url))


# --- Failed payment -----------------------------------------------------------


def test_decline_retry_and_switch(guest, user):
    decline_payments(user)
    form = ready(guest)
    html = page(guest.post("/payment/", form | {"method": ONLINE}))
    assert "The simulated payment was declined." in html
    unused = hidden(html, "attempt_id")
    assert unused != form["attempt_id"] and hidden(html, "token")

    repeat = page(guest.post("/payment/", form | {"method": ONLINE}))  # a page refresh
    assert hidden(repeat, "attempt_id") == unused
    assert PaymentAttempt.objects.count() == 1 and not Booking.objects.exists()

    response = guest.post("/payment/", form | {"method": HOTEL, "attempt_id": unused})
    assert response.url.startswith("/confirmation/")
    assert written() == (1, 1, 1, 1) and Payment.objects.get().status == "unpaid"


def test_a_tampered_token_books_nothing(guest):
    form = ready(guest)
    response = guest.post("/payment/", form | {"method": HOTEL, "token": form["token"] + "x"})
    assert response.url == "/checkout/" and written() == (0, 0, 0, 0)


@pytest.mark.parametrize("path", ["/checkout/", "/payment/"])
def test_booking_posts_need_csrf(user, path):
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(user)
    assert strict.post(path, {}).status_code == 403


# --- Confirmation and PDF access ----------------------------------------------


def booked(user, method=HOTEL, **guest):
    deluxe = RoomType.objects.get(slug="classic-room")
    return Checkout(user, deluxe, stay_in(nights=4), **guest).confirm(method).booking


def test_only_the_owner_opens_the_confirmation_and_pdf(client, user, catalogue):
    booking = booked(user)
    page_url = f"/confirmation/{booking.reference}/"
    pdf_url = f"{page_url}pdf/"
    assert client.get(pdf_url).url == f"/login/?next={pdf_url}"

    client.force_login(user)
    response = client.get(pdf_url)
    assert response.status_code == 200 and response.content.startswith(b"%PDF")
    assert response["Content-Type"] == "application/pdf"
    assert response["Content-Disposition"] == f'attachment; filename="{booking.reference}.pdf"'
    for directive in ("private", "no-store"):
        assert directive in response["Cache-Control"]

    other = User.objects.create_user("o@example.test", "x-Long-pass-123", full_name="O")
    staff = User.objects.create_superuser("s@example.test", "x-Long-pass-123", full_name="S")
    for stranger in (other, staff):
        client.force_login(stranger)
        assert client.get(page_url).status_code == 404
        assert client.get(pdf_url).status_code == 404

    Booking.objects.update(status=BookingStatus.CANCELLED)
    client.force_login(user)
    assert client.get(pdf_url).status_code == 404
    assert client.get(page_url).url == f"/my-bookings/{booking.reference}/"


def test_confirmation_actions(client, user, catalogue):
    booking = booked(user)
    client.force_login(user)
    html = page(client.get(f"/confirmation/{booking.reference}/"))
    assert re.search(r'<a href="/my-bookings/"[^>]*>View My Bookings</a>', html)
    assert html.count(f"/confirmation/{booking.reference}/pdf/") == 1  # no second download
    assert "Download" not in html


@pytest.mark.parametrize(
    "language, expected, total",
    [("en", "Classic Room", "Total due at hotel"), ("ar", "غرفة كلاسيك", "المستحق في الفندق")],
)
def test_pdf_content_follows_the_language(client, user, catalogue, language, expected, total):
    booking = booked(user, special_requests="طابق علوي\nQuiet room, please " * 8)
    with translation.override(language):
        rows = dict(confirmation_rows(booking))
        data = confirmation_pdf(booking)
    values = " ".join(rows.values())
    assert expected in values and booking.reference in values and "289.000 JOD" in values
    assert any(total in label for label in rows)
    assert data.startswith(b"%PDF") and len(data) > 10_000


def test_arabic_booking_pages(guest):
    guest.cookies["django_language"] = "ar"
    form = ready(guest)
    pages = [page(guest.get("/checkout/")), page(guest.get("/payment/"))]
    response = guest.post("/payment/", form | {"method": ONLINE})
    pages.append(page(guest.get(response.url)))
    for html in pages:
        assert '<html lang="ar" dir="rtl">' in html
        for english in ("Checkout", "Payment", "Confirm", "Guest details", "Share"):
            assert not re.search(rf">\s*{english}[^<]*<", html), english
