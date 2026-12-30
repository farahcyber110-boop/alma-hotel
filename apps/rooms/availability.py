"""What is free over a stay. Read-only: nothing here allocates, locks or holds a room.

A result is true only at the moment it is read. Final confirmation must lock and check again.
"""

from django.db.models import Exists, OuterRef

from apps.bookings.models import Booking, BookingStatus
from apps.rooms.models import Room, RoomBlock, RoomType

INACTIVE = "inactive"
CAPACITY = "capacity"
UNAVAILABLE = "unavailable"


def free_rooms(stay):
    """Active rooms of active types with no booking or maintenance block over the stay.

    Two ranges overlap when each starts before the other ends, so a departure and an arrival
    on the same day do not. Every booking except a cancelled one keeps its nights, matching the
    database exclusion constraint.
    """
    bookings = Booking.objects.filter(
        room=OuterRef("pk"), check_in__lt=stay.check_out, check_out__gt=stay.check_in
    ).exclude(status=BookingStatus.CANCELLED)
    blocks = RoomBlock.objects.filter(
        room=OuterRef("pk"), start_date__lt=stay.check_out, end_date__gt=stay.check_in
    )
    return (
        Room.objects.filter(is_active=True, room_type__is_active=True)
        .filter(~Exists(bookings), ~Exists(blocks))
        .order_by("room_number")
    )


def available_room_types(stay):
    """Room types that hold the guests and have at least one free room, cheapest first."""
    return RoomType.objects.filter(
        Exists(free_rooms(stay).filter(room_type=OuterRef("pk"))),
        is_active=True,
        max_guests__gte=stay.guests,
    )


def room_type_problem(room_type, stay):
    """Why this type cannot be booked for the stay, or None."""
    if not room_type.is_active:
        return INACTIVE
    if stay.guests > room_type.max_guests:
        return CAPACITY
    if not free_rooms(stay).filter(room_type=room_type).exists():
        return UNAVAILABLE
    return None
