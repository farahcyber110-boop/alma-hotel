"""Stage 06 QA: the admin in Arabic, and what it says when a form is wrong."""

import re
from datetime import timedelta
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps.bookings import lifecycle
from apps.core.dates import hotel_today
from apps.offers.models import Offer
from apps.rooms.availability import free_rooms
from apps.rooms.models import Room, RoomType
from apps.rooms.stay import Stay

from .stored import make_super, stored
from .test_admin import form_data

pytestmark = pytest.mark.django_db


@pytest.fixture
def boss(client):
    person = make_super()
    client.force_login(person)
    client.cookies["django_language"] = "ar"
    return person


def page(client, url):
    return client.get(url).content.decode()


def test_each_payment_row_opens_the_payment(client, boss, user, room):
    booking = stored(user, room, 5)
    html = page(client, "/admin/payments/payment/")
    assert f"/admin/payments/payment/{booking.payment.pk}/change/" in html
    assert not re.search(r"<a [^>]*>\s*<a ", html)


def test_no_field_label_is_left_in_english(client, boss, user, room):
    booking = stored(user, room, 5)
    for url in (
        f"/admin/bookings/booking/{booking.pk}/change/",
        "/admin/rooms/roomtype/add/",
        "/admin/offers/offer/add/",
        "/admin/rooms/amenity/add/",
        "/admin/rooms/roomblock/add/",
        "/admin/payments/payment/",
    ):
        html = page(client, url)
        labels = re.findall(r"<label[^>]*>([^<]+)<|<th[^>]*>\s*<div[^>]*>\s*<a[^>]*>([^<]+)<", html)
        english = [a or b for a, b in labels if re.search(r"[A-Za-z]{3}", a or b)]
        assert not english, (url, english)


def test_permission_names_and_stored_codes_are_translated(client, boss, user, room):
    booking = stored(user, room, 5)
    html = page(client, f"/admin/accounts/user/{user.pk}/change/")
    assert "Can add" not in html
    assert "Can cancel a booking" not in html
    assert "إلغاء حجز" in html
    assert ">en<" not in page(client, f"/admin/bookings/booking/{booking.pk}/change/")


def test_the_picker_widget_has_arabic_text(client, boss):
    catalog = page(client, "/admin/jsi18n/")
    assert "Choose all %s" in catalog
    assert "\\u0627\\u062e\\u062a\\u064a\\u0627\\u0631" in catalog  # "اختيار"


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"discount_pct": "150"}, None),
        ({"discount_pct": "0"}, None),
        ({"valid_from": "2030-02-01", "valid_until": "2030-01-01"}, None),
    ],
)
def test_an_invalid_offer_is_refused_with_a_message(client, boss, catalogue, change, field):
    offer = Offer.objects.get(slug="suite-escape")
    url = f"/admin/offers/offer/{offer.pk}/change/"
    data = form_data(client.get(url))
    response = client.post(url, data | change)
    assert response.status_code == 200
    errors = str(response.context["errors"])
    assert errors
    assert not re.search(r"offer_(discount_range|validity_order)", errors), errors
    offer.refresh_from_db()
    assert offer.discount_pct == 10 and offer.valid_from is None


def test_an_invalid_room_or_block_is_refused_with_a_message(client, boss, catalogue):
    first, second = Room.objects.order_by("room_number")[:2]
    response = client.post(
        "/admin/rooms/room/add/",
        {"room_number": first.room_number, "room_type": second.room_type_id},
    )
    assert response.context["errors"]
    start = hotel_today() + timedelta(days=10)
    response = client.post(
        "/admin/rooms/roomblock/add/",
        {"room": first.pk, "start_date": start, "end_date": start, "reason": "x"},
    )
    assert response.context["errors"]
    deluxe = RoomType.objects.get(slug="classic-room")
    url = f"/admin/rooms/roomtype/{deluxe.pk}/change/"
    response = client.post(url, form_data(client.get(url)) | {"nightly_price": "-1"})
    assert response.context["errors"]


def test_an_enormous_picture_in_a_small_file_is_refused(client, boss, catalogue):
    buffer = BytesIO()
    Image.new("1", (6500, 6500)).save(buffer, "PNG")
    assert buffer.tell() < 100_000
    offer = Offer.objects.get(slug="stay-longer")
    url = f"/admin/offers/offer/{offer.pk}/change/"
    picture = SimpleUploadedFile("big.png", buffer.getvalue(), "image/png")
    response = client.post(url, form_data(client.get(url)) | {"image": picture})
    assert response.status_code == 200
    assert "6000" in str(response.context["errors"])


HOSTILE = '<script>alert("x")</script>'


def test_hostile_text_is_escaped_wherever_it_is_shown(client, boss, user, room):
    booking = stored(user, room, 5)
    booking.guest_name = booking.special_requests = HOSTILE
    booking.save()
    user.full_name = HOSTILE
    user.save()
    urls = [
        "/admin/bookings/booking/",
        f"/admin/bookings/booking/{booking.pk}/change/",
        f"/admin/bookings/booking/{booking.pk}/do/cancel/",
        "/admin/accounts/guest/",
        f"/admin/accounts/guest/{user.pk}/change/",
        "/admin/payments/payment/",
    ]
    for url in urls:
        assert HOSTILE not in page(client, url), url
    client.force_login(user)
    for url in (
        f"/my-bookings/{booking.reference}/",
        f"/confirmation/{booking.reference}/",
        "/account/",
        "/account/edit/",
    ):
        assert HOSTILE not in page(client, url), url


def test_nights_stay_blocked_after_an_early_check_out(client, boss, user, room):
    booking = stored(user, room, 0, 4)
    lifecycle.check_in(booking.pk, boss)
    lifecycle.check_out(booking.pk, boss)
    later = booking.check_in + timedelta(days=2)
    assert room not in free_rooms(Stay(later, booking.check_out, 2))
    assert room in free_rooms(Stay(booking.check_out, booking.check_out + timedelta(days=1), 2))


def test_refund_and_payment_lines_keep_their_order_in_arabic(client, boss, user, room):
    booking = stored(user, room, 5)
    lifecycle.record_payment(booking.pk, boss)
    lifecycle.cancel(booking.pk, boss, "x")
    lifecycle.record_refund(booking.pk, boss, "<b>cash</b>", handled=True)
    html = page(client, f"/admin/bookings/booking/{booking.pk}/change/")
    assert '<bdi dir="ltr">170.000 JOD</bdi>' in html
    assert "<b>cash</b>" not in html and "&lt;b&gt;cash" in html
