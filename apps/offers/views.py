from django.shortcuts import get_object_or_404, render
from django.urls import reverse

from apps.bookings.links import rooms_url
from apps.offers.services import conditions, current_offers, room_types_for_offer
from apps.rooms.models import RoomType


def booking_url(offer):
    """Where "Book with This Offer" goes: the only eligible room, or the eligible list."""
    slugs = list(
        room_types_for_offer(offer, RoomType.objects.filter(is_active=True)).values_list(
            "slug", flat=True
        )[:2]
    )
    if not slugs:
        return None
    if len(slugs) == 1:
        return f"{reverse('room_detail', args=[slugs[0]])}?offer={offer.slug}"
    return rooms_url(offer_slug=offer.slug)


def offer_list(request):
    offers = [(offer, booking_url(offer)) for offer in current_offers()]
    return render(request, "offers/list.html", {"offers": offers})


def offer_detail(request, slug):
    offer = get_object_or_404(current_offers(), slug=slug)
    return render(
        request,
        "offers/detail.html",
        {"offer": offer, "conditions": conditions(offer), "book_url": booking_url(offer)},
    )
