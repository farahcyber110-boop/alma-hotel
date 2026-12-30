"""Inventory locks and the writes that change what can be sold.

One lock order everywhere: RoomType → Offer → Room → Booking → Payment, by primary key within a
table. Anything that changes inventory takes the room type lock first.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from apps.bookings.models import Booking, BookingStatus
from apps.core.dates import hotel_today
from apps.rooms.models import Room, RoomBlock, RoomType


def lock_room_types(*pks):
    """Lock room types until the current transaction ends. Returns them by primary key."""
    locked = RoomType.objects.select_for_update().filter(pk__in=pks).order_by("pk")
    return {room_type.pk: room_type for room_type in locked}


def check_room_block(room, start_date, end_date):
    """Lock the room, and refuse a block over nights that are sold. Call inside a transaction."""
    lock_room_types(room.room_type_id)
    room = Room.objects.select_for_update().get(pk=room.pk)
    sold = Booking.objects.filter(
        room=room, check_in__lt=end_date, check_out__gt=start_date
    ).exclude(status=BookingStatus.CANCELLED)
    if sold.exists():
        raise ValidationError(_("This room has a booking during those dates."))
    return room


@transaction.atomic
def create_room_block(room, start_date, end_date, *, reason, actor):
    """Take a room out of service over [start_date, end_date), unless it is already sold."""
    room = check_room_block(room, start_date, end_date)
    return RoomBlock.objects.create(
        room=room, start_date=start_date, end_date=end_date, reason=reason, created_by=actor
    )


@transaction.atomic
def delete_room_block(block):
    """Return a room to service. A block is not booking history, so it may be removed."""
    lock_room_types(block.room.room_type_id)
    block.delete()


def check_room_change(room_pk, room_type_pk, is_active):
    """Lock, and refuse to move or deactivate a room that guests are still due to use."""
    current = Room.objects.get(pk=room_pk)
    lock_room_types(current.room_type_id, room_type_pk)
    room = Room.objects.select_for_update().get(pk=room_pk)
    moving = room.room_type_id != room_type_pk
    if not moving and (is_active or not room.is_active):
        return
    due = Booking.objects.filter(
        Q(check_out__gt=hotel_today()) | Q(status=BookingStatus.CHECKED_IN), room=room
    ).exclude(status=BookingStatus.CANCELLED)
    if due.exists():
        raise ValidationError(
            _("This room has current or future bookings, so it cannot be moved or deactivated.")
        )
