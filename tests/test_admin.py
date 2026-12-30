"""The admin: who may see and do what, through the real pages and direct addresses."""

from datetime import timedelta
from decimal import Decimal
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from PIL import Image

from apps.accounts.models import User
from apps.bookings.models import Booking, BookingStatus
from apps.core.dates import hotel_today
from apps.core.models import HotelProfile
from apps.offers.models import Offer
from apps.payments.models import Payment
from apps.rooms.models import Room, RoomBlock, RoomImage, RoomType

from .stored import make_staff, make_super, stored

pytestmark = pytest.mark.django_db
BOOKINGS = "/admin/bookings/booking/"
ACTIONS = ["check-in", "check-out", "cancel", "record-payment", "record-refund"]


@pytest.fixture
def staff(client):
    person = make_staff()
    client.force_login(person)
    return person


@pytest.fixture
def boss(client):
    person = make_super()
    client.force_login(person)
    return person


def act(client, booking, action, data=None):
    return client.post(f"{BOOKINGS}{booking.pk}/do/{action}/", data or {}, follow=True)


def status(booking):
    booking.refresh_from_db()
    return booking.status


def form_data(response):
    """What the browser would send back for an admin change form, inlines included."""
    forms = [response.context["adminform"].form]
    for inline in response.context.get("inline_admin_formsets", []):
        forms.append(inline.formset.management_form)
        forms += list(inline.formset.forms)
    data = {}
    for form in forms:
        for name in form.fields:
            value = form[name].value()
            if value is None or value is False or hasattr(value, "url"):
                continue
            data[form.add_prefix(name)] = value
    return data


# --- Looking -------------------------------------------------------------------


def test_staff_search_and_filter_bookings(client, staff, user, room):
    booking = stored(user, room, 5)
    for query in (booking.reference, "Snapshot Name", "snapshot@example", user.email):
        assert booking.reference in client.get(BOOKINGS, {"q": query}).content.decode(), query
    assert booking.reference not in client.get(BOOKINGS, {"q": "nobody"}).content.decode()
    for params in (
        {"status__exact": "confirmed"},
        {"payment__method__exact": "pay_at_hotel"},
        {"payment__status__exact": "unpaid"},
        {"check_in__gte": str(hotel_today()), "check_in__lt": "2100-01-01"},
    ):
        assert booking.reference in client.get(BOOKINGS, params).content.decode(), params
    html = client.get(f"{BOOKINGS}{booking.pk}/change/").content.decode()
    assert "Price as sold" in html and 'name="total"' not in html


def test_the_index_lists_only_what_staff_may_open(client, staff):
    html = client.get("/admin/").content.decode()
    for address in (
        "/admin/bookings/booking/",
        "/admin/payments/payment/",
        "/admin/rooms/roomblock/",
        "/admin/accounts/guest/",
    ):
        assert address in html
    for address in ("/admin/accounts/user/", "/admin/auth/group/", "/admin/core/hotelprofile/"):
        assert address not in html
        assert client.get(address).status_code == 403


@pytest.mark.parametrize("who", ["anonymous", "guest"])
def test_guests_cannot_reach_the_admin(client, user, room, who):
    booking = stored(user, room, 5)
    if who == "guest":
        client.force_login(user)
    for url in [BOOKINGS, f"{BOOKINGS}{booking.pk}/change/"] + [
        f"{BOOKINGS}{booking.pk}/do/{a}/" for a in ACTIONS
    ]:
        response = client.post(url, {"reason": "r"})
        assert response.status_code == 302 and "/admin/login/" in response.url, url
    assert status(booking) == BookingStatus.CONFIRMED


def test_staff_without_the_role_can_do_nothing(client, user, room):
    booking = stored(user, room, 5)
    client.force_login(make_staff("new@example.test", role=False))
    assert client.get(BOOKINGS).status_code == 403
    for action in ACTIONS:
        assert client.post(f"{BOOKINGS}{booking.pk}/do/{action}/", {}).status_code == 403
    assert status(booking) == BookingStatus.CONFIRMED


# --- Acting ----------------------------------------------------------------------


def test_only_the_possible_actions_are_offered(client, staff, user, room):
    booking = stored(user, room, 5)
    html = client.get(f"{BOOKINGS}{booking.pk}/change/").content.decode()
    offered = [a for a in ACTIONS if f"/{booking.pk}/do/{a}/" in html]
    assert offered == ["cancel", "record-payment"]


def test_opening_an_action_changes_nothing_and_posting_needs_csrf(client, staff, user, room):
    booking = stored(user, room, 5)
    url = f"{BOOKINGS}{booking.pk}/do/cancel/"
    assert client.get(url).status_code == 200 and status(booking) == "confirmed"
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(staff)
    assert strict.post(url, {"reason": "r"}).status_code == 403
    assert status(booking) == "confirmed"


def test_staff_run_the_whole_lifecycle(client, staff, user, room):
    today_stay = stored(user, room, 0)
    for action, expected in [("check-in", "checked_in"), ("check-out", "checked_out")]:
        assert "Done" in act(client, today_stay, action).content.decode()
        assert status(today_stay) == expected
    act(client, today_stay, "record-payment")
    assert Payment.objects.get(booking=today_stay).recorded_by == staff

    future = stored(user, room, 10, paid=True)
    assert "This field is required" in act(client, future, "cancel").content.decode()
    assert status(future) == "confirmed"
    act(client, future, "cancel", {"reason": "Phoned"})
    assert status(future) == "cancelled"
    act(client, future, "record-refund", {"note": "x"})  # not confirmed
    assert Payment.objects.get(booking=future).status == "paid"
    act(client, future, "record-refund", {"handled": "on", "note": "Returned"})
    assert Payment.objects.get(booking=future).status == "refunded"


def test_a_refused_action_says_why(client, staff, user, room):
    booking = stored(user, room, 0)
    html = act(client, booking, "cancel", {"reason": "r"}).content.decode()
    assert "cannot be cancelled on or after" in html and status(booking) == "confirmed"


@pytest.mark.parametrize("who", ["staff", "boss"])
def test_history_cannot_be_added_edited_or_deleted(client, user, room, who):
    booking = stored(user, room, 5)
    client.force_login(make_staff() if who == "staff" else make_super())
    payment = booking.payment
    assert client.get(f"{BOOKINGS}add/").status_code == 403
    assert client.post(f"{BOOKINGS}{booking.pk}/change/", {"total": "1"}).status_code == 403
    for url in (
        f"{BOOKINGS}{booking.pk}/delete/",
        f"/admin/payments/payment/{payment.pk}/delete/",
    ):
        assert client.post(url, {"post": "yes"}).status_code == 403, url
    assert client.post(f"/admin/payments/payment/{payment.pk}/change/", {}).status_code == 403
    client.post(BOOKINGS, {"action": "delete_selected", "_selected_action": [booking.pk]})
    booking.refresh_from_db()
    assert booking.total == Decimal("170.000") and Payment.objects.count() == 1


# --- Inventory -------------------------------------------------------------------


def block_data(room, start, nights=2):
    first = hotel_today() + timedelta(days=start)
    return {
        "room": room.pk,
        "start_date": first,
        "end_date": first + timedelta(days=nights),
        "reason": "Painting",
    }


def test_staff_add_and_lift_maintenance(client, staff, user, room):
    stored(user, room, 5)
    add = "/admin/rooms/roomblock/add/"
    html = client.post(add, block_data(room, 6)).content.decode()
    assert "has a booking during those dates" in html and not RoomBlock.objects.exists()
    assert "end date must be after" in client.post(add, block_data(room, 20, 0)).content.decode()

    assert client.post(add, block_data(room, 7)).status_code == 302  # the day they leave
    block = RoomBlock.objects.get()
    assert block.created_by == staff
    assert client.post(f"/admin/rooms/roomblock/{block.pk}/change/", {}).status_code == 403
    client.post(f"/admin/rooms/roomblock/{block.pk}/delete/", {"post": "yes"})
    assert not RoomBlock.objects.exists()


def test_a_room_in_use_stays_in_service(client, staff, user, room):
    stored(user, room, 5)
    url = f"/admin/rooms/room/{room.pk}/change/"
    html = client.post(url, {}).content.decode()  # unticking "active"
    assert "cannot be moved or deactivated" in html
    room.refresh_from_db()
    assert room.is_active

    Booking.objects.update(status=BookingStatus.CANCELLED)
    assert client.post(url, {}).status_code == 302
    room.refresh_from_db()
    assert not room.is_active


def test_staff_cannot_move_or_add_a_room(client, staff, room, room_type):
    other = RoomType.objects.create(
        **{
            f: getattr(room_type, f)
            for f in ("name_ar", "description_en", "description_ar", "bed_en", "bed_ar")
        },
        slug="other",
        name_en="Other",
        view_en="v",
        view_ar="v",
        nightly_price=1,
        max_guests=1,
        area_sqm=1,
    )
    url = f"/admin/rooms/room/{room.pk}/change/"
    client.post(url, {"room_type": other.pk, "room_number": "1", "is_active": "on"})
    room.refresh_from_db()
    assert (room.room_type, room.room_number) == (room_type, "901")
    assert client.get("/admin/rooms/room/add/").status_code == 403


# --- Rates, offers, settings and people -------------------------------------------


def test_staff_cannot_change_rates_offers_or_settings(client, staff, catalogue):
    deluxe, offer = catalogue["classic-room"], Offer.objects.get(slug="stay-longer")
    for url in (
        f"/admin/rooms/roomtype/{deluxe.pk}/change/",
        f"/admin/offers/offer/{offer.pk}/change/",
        "/admin/core/hotelprofile/1/change/",
    ):
        assert client.post(url, {"nightly_price": "1", "discount_pct": "99"}).status_code == 403
    deluxe.refresh_from_db()
    offer.refresh_from_db()
    assert (deluxe.nightly_price, offer.discount_pct) == (Decimal("85.000"), Decimal("15.00"))


def test_super_admin_changes_a_rate_without_touching_history(client, boss, user, catalogue):
    deluxe = catalogue["classic-room"]
    booking = stored(user, deluxe.rooms.first(), 5)
    url = f"/admin/rooms/roomtype/{deluxe.pk}/change/"
    data = form_data(client.get(url)) | {"nightly_price": "99.000"}
    assert client.post(url, data).status_code == 302
    deluxe.refresh_from_db()
    booking.refresh_from_db()
    assert deluxe.nightly_price == Decimal("99.000")
    assert booking.nightly_rate == Decimal("85.000")
    assert client.post(f"/admin/rooms/roomtype/{deluxe.pk}/delete/", {}).status_code == 403


def test_the_cover_photo_moves_in_one_save(client, boss, catalogue):
    deluxe = catalogue["classic-room"]
    url = f"/admin/rooms/roomtype/{deluxe.pk}/change/"
    data = form_data(client.get(url))
    covers = [k for k in data if k.startswith("images-") and k.endswith("is_cover")]
    assert covers == ["images-0-is_cover"]
    del data["images-0-is_cover"]
    two = data | {"images-0-is_cover": "on", "images-1-is_cover": "on"}
    assert "only one cover" in client.post(url, two).content.decode()
    assert client.post(url, data | {"images-1-is_cover": "on"}).status_code == 302
    cover = RoomImage.objects.get(room_type=deluxe, is_cover=True)
    assert cover.display_order == 1


def upload(format_name, name):
    buffer = BytesIO()
    Image.new("RGB", (8, 8)).save(buffer, format_name)
    return SimpleUploadedFile(name, buffer.getvalue())


@pytest.mark.parametrize("format_name, ok", [("PNG", True), ("GIF", False)])
def test_uploaded_photos_are_checked(client, boss, catalogue, format_name, ok):
    offer = Offer.objects.get(slug="stay-longer")
    url = f"/admin/offers/offer/{offer.pk}/change/"
    data = form_data(client.get(url)) | {"image": upload(format_name, f"p.{format_name.lower()}")}
    response = client.post(url, data)
    assert (response.status_code == 302) == ok
    if not ok:
        assert "JPEG, PNG or WebP" in response.content.decode()


def test_guest_records(client, user):
    boss, desk = make_super(), make_staff()
    url = f"/admin/accounts/guest/{user.pk}/change/"
    client.force_login(desk)
    listing = client.get("/admin/accounts/guest/").content.decode()
    rows = listing.split('id="result_list"')[1].split("</table>")[0]  # the menu names the reader
    assert user.email in rows and desk.email not in rows
    html = client.get(url).content.decode()
    assert user.email in html and "pbkdf2" not in html and 'name="is_staff"' not in html
    assert client.post(url, {"full_name": "Changed"}).status_code == 403

    client.force_login(boss)
    assert client.post(url, {"full_name": "Changed", "is_staff": "on"}).status_code == 302
    user.refresh_from_db()
    assert (user.full_name, user.is_staff, user.is_active) == ("Changed", False, False)


@pytest.mark.parametrize("target", ["self", "new"])
def test_staff_cannot_raise_their_own_access(client, staff, target):
    url = (
        "/admin/accounts/user/add/"
        if target == "new"
        else f"/admin/accounts/user/{staff.pk}/change/"
    )
    assert client.post(url, {"is_superuser": "on", "email": "x@example.test"}).status_code == 403
    assert not User.objects.get(pk=staff.pk).is_superuser
    assert User.objects.count() == 1


def test_the_admin_speaks_arabic_right_to_left(client, staff, user, room):
    booking = stored(user, room, 5)
    client.cookies["django_language"] = "ar"
    html = client.get(f"{BOOKINGS}{booking.pk}/change/").content.decode()
    assert 'dir="rtl"' in html and "إلغاء الحجز" in html and "Cancel booking" not in html
    assert HotelProfile.objects.count() == 0  # admin needs no seeded data
    assert Room.objects.count() == 1


def test_arabic_admin_prices_use_a_decimal_point(client, staff, user, room):
    booking = stored(user, room, 10, 2)
    client.cookies["django_language"] = "ar"
    page = client.get(f"{BOOKINGS}{booking.pk}/change/").content.decode()
    assert f"{booking.total:.3f}" in page
    assert f"{booking.total:.3f}".replace(".", ",") not in page


def test_an_account_with_bookings_cannot_be_deleted(client, boss, user, room):
    booking = stored(user, room, 5)
    client.post(f"/admin/accounts/user/{user.pk}/delete/", {"post": "yes"})
    assert User.objects.filter(pk=user.pk).exists()
    assert Booking.objects.filter(pk=booking.pk).exists()
