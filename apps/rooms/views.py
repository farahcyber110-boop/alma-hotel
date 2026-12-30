from django.shortcuts import get_object_or_404, render
from django.urls import reverse

from apps.bookings import draft
from apps.bookings.links import STAY_FIELDS, rooms_url, stay_initial
from apps.offers.services import OfferChoice, current_offers, room_types_for_offer
from apps.rooms.availability import available_room_types
from apps.rooms.forms import StayForm
from apps.rooms.models import RoomType
from apps.rooms.stay import default_stay


def room_list(request):
    """Browse all types, or show what is free for searched dates; either can be offer mode."""
    params, session = request.GET, request.session
    slug = params.get("offer")
    offer = current_offers().filter(slug=slug).first() if slug else None
    if offer:
        draft.choose_offer(session, OfferChoice.explicit(offer.slug))
    else:
        draft.browse_rooms(session)

    searched = any(name in params for name in STAY_FIELDS)
    stay = None
    room_types = RoomType.objects.filter(is_active=True)
    if searched:
        form = StayForm(params)
        if form.is_valid():
            stay = form.stay
            draft.set_stay(session, stay)
            room_types = available_room_types(stay)
        else:
            room_types = room_types.none()
    else:
        form = StayForm(initial=stay_initial(params, draft.load(session).stay or default_stay()))
    if offer:
        room_types = room_types_for_offer(offer, room_types)

    return render(
        request,
        "rooms/list.html",
        {
            "room_types": room_types.prefetch_related("images"),
            "form": form,
            "searched": searched,
            "stay": stay,
            "offer": offer,
            "offer_missing": bool(slug) and offer is None,
            "card_query": "?from=search" if stay else "",
            "browse_url": rooms_url(offer_slug=offer.slug if offer else None),
        },
    )


def room_detail(request, slug):
    room_type = get_object_or_404(
        RoomType.objects.prefetch_related("images", "amenities"), slug=slug, is_active=True
    )
    session = request.session
    chosen = request.GET.get("offer")
    if chosen and current_offers().filter(slug=chosen).exists():
        draft.choose_offer(session, OfferChoice.explicit(chosen))

    saved = draft.load(session)
    offer_slug = saved.offer.slug if saved.offer.mode == OfferChoice.EXPLICIT else None
    from_search = request.GET.get("from") == "search" and saved.stay is not None
    stay_url = reverse("select_stay", args=[slug])
    return render(
        request,
        "rooms/detail.html",
        {
            "room": room_type,
            "images": room_type.images.all(),
            "amenities": [a for a in room_type.amenities.all() if a.is_active],
            "stay": saved.stay,
            "offer": current_offers().filter(slug=offer_slug).first() if offer_slug else None,
            "stay_url": stay_url + ("?from=search" if from_search else ""),
            "back_url": rooms_url(saved.stay if from_search else None, offer_slug),
        },
    )
