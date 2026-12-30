"""My Bookings and Booking Details: the guest's own records, read only."""

import re

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.bookings.models import Booking, BookingStatus
from apps.bookings.presentation import nights_text, payment_line
from apps.core.dates import hotel_today
from apps.core.models import HotelProfile

UPCOMING, PAST, CANCELLED = "upcoming", "past", "cancelled"


def tab_bookings(user, tab, today=None):
    """The guest's bookings for one tab (UI_UX_SPEC §10). Every booking is in exactly one."""
    today = today or hotel_today()
    own = Booking.objects.filter(user=user)
    if tab == CANCELLED:
        return own.filter(status=BookingStatus.CANCELLED).order_by("-check_in", "-id")
    live = own.exclude(status=BookingStatus.CANCELLED)
    finished = Q(status=BookingStatus.CHECKED_OUT) | Q(check_out__lte=today)
    if tab == PAST:
        return live.filter(finished).order_by("-check_out", "-id")
    return live.exclude(finished).order_by("check_in", "id")


def _entry(booking):
    label, amount = payment_line(booking)
    return {
        "booking": booking,
        "nights_text": nights_text((booking.check_out - booking.check_in).days),
        "payment_label": label,
        "payment_amount": amount,
    }


def _cover(booking):
    """The room type's cover photo for the list; the images are prefetched."""
    return next((i for i in booking.room_type.images.all() if i.is_cover), None)


@never_cache
@login_required
@require_GET
def my_bookings(request):
    tab = request.GET.get("tab")
    if tab not in (PAST, CANCELLED):
        tab = UPCOMING
    bookings = (
        tab_bookings(request.user, tab)
        .select_related("payment", "room_type")
        .prefetch_related("room_type__images")
    )
    entries = [_entry(b) | {"cover": _cover(b)} for b in bookings]
    return render(request, "bookings/my_bookings.html", {"tab": tab, "entries": entries})


@never_cache
@login_required
@require_GET
def booking_detail(request, reference):
    booking = get_object_or_404(
        Booking.objects.select_related("payment", "room_type"),
        reference=reference,
        user=request.user,
    )
    cancelled = booking.status == BookingStatus.CANCELLED
    profile = HotelProfile.objects.filter(pk=1).first()
    today = hotel_today()
    finished = booking.status == BookingStatus.CHECKED_OUT or booking.check_out <= today
    tab = CANCELLED if cancelled else PAST if finished else UPCOMING
    return render(
        request,
        "bookings/booking_detail.html",
        {
            **_entry(booking),
            "cancelled": cancelled,
            "nights": (booking.check_out - booking.check_in).days,
            "cover": booking.room_type.images.filter(is_cover=True).first(),
            "hotel": profile,
            "dial": re.sub(r"[^\d+]", "", profile.phone) if profile else "",
            "back_url": f"{reverse('my_bookings')}?tab={tab}",
        },
    )
