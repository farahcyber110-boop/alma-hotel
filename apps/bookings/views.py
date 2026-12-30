from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from apps.bookings import draft
from apps.bookings.links import STAY_FIELDS, stay_initial
from apps.bookings.quotes import build_quote
from apps.offers.services import NO_OFFER, OfferChoice, current_offers, problem_message
from apps.rooms.availability import available_room_types
from apps.rooms.forms import StayForm
from apps.rooms.models import RoomType
from apps.rooms.stay import default_stay


def _choose_offer(session, value):
    if value == "none":
        draft.choose_offer(session, NO_OFFER)
    elif value and current_offers().filter(slug=value).exists():
        draft.choose_offer(session, OfferChoice.explicit(value))


@require_http_methods(["GET", "POST"])
def select_stay(request, slug):
    """Select Your Stay. Saves the choice and shows a fresh quote; it books and holds nothing."""
    room_type = get_object_or_404(
        RoomType.objects.prefetch_related("images"), slug=slug, is_active=True
    )
    session = request.session
    origin = "?from=search" if request.GET.get("from") == "search" else ""
    here = reverse("select_stay", args=[slug]) + origin
    draft.select_room(session, room_type)
    form = None

    if request.method == "POST":
        if request.POST.get("action") == "offer":
            _choose_offer(session, request.POST.get("offer"))
            return redirect(here)
        form = StayForm(request.POST)
        if form.is_valid():
            draft.set_stay(session, form.stay)
            return redirect(here)

    saved = draft.load(session)
    quote = None
    if form is None:
        initial = stay_initial(request.GET, saved.stay or default_stay())
        form = StayForm(initial=initial)
        # A quote is shown only for the dates on screen.
        if saved.stay and all(initial[f] == str(getattr(saved.stay, f)) for f in STAY_FIELDS):
            quote = build_quote(room_type, saved.stay, saved.offer)

    context = {
        "room": room_type,
        "cover": next((i for i in room_type.images.all() if i.is_cover), None),
        "form": form,
        "quote": quote,
        "back_url": reverse("room_detail", args=[slug]) + origin,
    }
    if quote:
        context["problems"] = [
            problem_message(p, quote.requested_offer) for p in quote.offer_problems
        ]
        if quote.room_problem:
            context["alternatives"] = available_room_types(quote.stay).exclude(pk=room_type.pk)
    return render(request, "bookings/select_stay.html", context)
