"""Stay dates, capacity and availability (AV01-AV05, AV11, AV12) on real PostgreSQL."""

from datetime import date, datetime, timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import translation

from apps.accounts.models import User
from apps.bookings.models import Booking
from apps.core.dates import hotel_today
from apps.rooms.availability import available_room_types, free_rooms, room_type_problem
from apps.rooms.forms import StayForm
from apps.rooms.models import Room, RoomBlock
from apps.rooms.stay import Stay, add_months, default_stay, validate_stay

TODAY = date(2030, 1, 1)


def errors_for(check_in, check_out, guests=2, today=TODAY):
    with pytest.raises(ValidationError) as error:
        validate_stay(check_in, check_out, guests, today=today)
    return set(error.value.error_dict)


def day(n):
    return TODAY + timedelta(days=n)


@pytest.mark.parametrize(
    "check_in, check_out, field",
    [
        (day(-1), day(1), "check_in"),  # past arrival
        (day(3), day(3), "check_out"),  # same day
        (day(3), day(2), "check_out"),  # reversed
        (None, day(2), "check_in"),
        (day(1), None, "check_out"),
        (datetime(2030, 1, 5, 14), day(9), "check_in"),  # no time of day
    ],
)
def test_invalid_dates_are_rejected(check_in, check_out, field):
    assert field in errors_for(check_in, check_out)


def test_one_night_from_today_is_accepted():
    stay = validate_stay(TODAY, day(1), 1, today=TODAY)
    assert stay.nights == 1


def test_arrival_and_length_limits():
    latest = date(2032, 1, 1)
    validate_stay(latest, latest + timedelta(days=365), 2, today=TODAY)
    assert errors_for(latest + timedelta(days=1), latest + timedelta(days=2)) == {"check_in"}
    assert errors_for(TODAY, day(366)) == {"check_out"}


def test_24_months_from_a_leap_day_ends_on_the_last_day_of_february():
    assert add_months(date(2028, 2, 29), 24) == date(2030, 2, 28)
    assert add_months(date(2030, 11, 30), 3) == date(2031, 2, 28)


@pytest.mark.parametrize("guests", [0, 5, -1, None, "2", True, 2.0])
def test_guest_count_outside_one_to_four_is_rejected(guests):
    assert errors_for(day(1), day(2), guests) == {"guests"}


def test_default_proposal_is_tonight_for_two():
    assert default_stay(TODAY) == Stay(TODAY, day(1), 2)


def test_stay_form_validates_and_translates():
    today = hotel_today()
    good = StayForm(
        {"check_in": today, "check_out": today + timedelta(days=4), "guests": "2"},
    )
    assert good.is_valid() and good.stay.nights == 4

    with translation.override("ar"):
        bad = StayForm(
            {"check_in": today, "check_out": today, "guests": "9"},
        )
        assert not bad.is_valid() and bad.stay is None
        assert bad.errors["check_out"] == ["يجب أن يكون تاريخ المغادرة بعد تاريخ الوصول."]
        assert bad.errors["guests"] == ["اختر من ضيف واحد إلى 4 ضيوف."]

    garbled = StayForm({"check_in": "31/02/2030", "check_out": "", "guests": "two"})
    assert not garbled.is_valid() and set(garbled.errors) == {"check_in", "check_out", "guests"}


# --- Inventory -------------------------------------------------------------


def stay(first=10, last=14, guests=2):
    return Stay(date(2030, 1, first), date(2030, 1, last), guests)


@pytest.mark.parametrize(
    "first, last, free",
    [
        (10, 14, False),  # identical
        (8, 11, False),  # overlaps the start
        (13, 16, False),  # overlaps the end
        (11, 12, False),  # inside
        (8, 16, False),  # surrounds
        (8, 10, True),  # departs the day the booking arrives
        (14, 16, True),  # arrives the day the booking departs
    ],
)
def test_booked_nights_use_half_open_ranges(make_booking, room, first, last, free):
    make_booking()
    assert (room in free_rooms(stay(first, last))) is free


@pytest.mark.parametrize(
    "status, free",
    [("confirmed", False), ("checked_in", False), ("checked_out", False), ("cancelled", True)],
)
def test_only_cancelled_bookings_release_nights(make_booking, room, status, free):
    make_booking(status=status)
    assert (room in free_rooms(stay())) is free


@pytest.mark.parametrize(
    "first, last, free",
    [(12, 13, False), (8, 11, False), (13, 20, False), (8, 10, True), (14, 16, True)],
)
def test_maintenance_blocks_use_the_same_boundaries(room, user, first, last, free):
    RoomBlock.objects.create(
        room=room,
        start_date=date(2030, 1, 10),
        end_date=date(2030, 1, 14),
        reason="paint",
        created_by=user,
    )
    assert (room in free_rooms(stay(first, last))) is free


def test_disabled_room_and_disabled_type_are_not_offered(room, room_type):
    assert room_type_problem(room_type, stay()) is None

    Room.objects.filter(pk=room.pk).update(is_active=False)
    assert room_type_problem(room_type, stay()) == "unavailable"
    assert not available_room_types(stay())

    Room.objects.filter(pk=room.pk).update(is_active=True)
    room_type.is_active = False
    room_type.save()
    assert room_type_problem(room_type, stay()) == "inactive"
    assert not free_rooms(stay())
    assert not available_room_types(stay())


def test_capacity_limits_the_types_offered(catalogue):
    slugs = {
        guests: [t.slug for t in available_room_types(stay(guests=guests))] for guests in (1, 3, 4)
    }
    assert slugs == {
        1: ["classic-room", "premium-room", "alma-suite"],
        3: ["premium-room", "alma-suite"],
        4: ["alma-suite"],
    }
    assert room_type_problem(catalogue["classic-room"], stay(guests=3)) == "capacity"


def test_type_stays_listed_until_its_last_room_is_taken(catalogue, make_booking):
    suite = catalogue["alma-suite"]
    creator = User.objects.create_user("staff@example.test", "x-Long-pass-123", full_name="S")
    first, second, third = suite.rooms.order_by("room_number")

    make_booking(room=first, room_type=suite)
    RoomBlock.objects.create(
        room=second,
        start_date=date(2030, 1, 1),
        end_date=date(2030, 2, 1),
        reason="r",
        created_by=creator,
    )
    assert list(free_rooms(stay()).filter(room_type=suite)) == [third]
    assert suite in available_room_types(stay())

    make_booking(room=third, room_type=suite)
    assert suite not in available_room_types(stay())
    assert room_type_problem(suite, stay()) == "unavailable"


def test_checking_availability_allocates_nothing(catalogue):
    list(available_room_types(stay()))
    list(free_rooms(stay()))
    assert Booking.objects.count() == 0
    assert free_rooms(stay()).count() == 19


def test_availability_is_one_query(catalogue, django_assert_num_queries):
    with django_assert_num_queries(1):
        list(available_room_types(stay()))
