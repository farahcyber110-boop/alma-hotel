from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _

from apps.bookings import draft
from apps.bookings.links import rooms_url, stay_initial
from apps.core.models import HotelProfile
from apps.offers.services import current_offers
from apps.rooms.forms import StayForm
from apps.rooms.models import Amenity, RoomType
from apps.rooms.stay import default_stay


def home(request):
    params = request.GET
    if "search" in params:
        form = StayForm(params)
        if form.is_valid():
            # A new search starts with the best offer again.
            draft.browse_rooms(request.session)
            draft.set_stay(request.session, form.stay)
            return redirect(rooms_url(form.stay))
    else:
        stay = draft.load(request.session).stay or default_stay()
        form = StayForm(initial=stay_initial(params, stay))

    return render(
        request,
        "core/home.html",
        {
            "form": form,
            "room_types": RoomType.objects.filter(is_active=True).prefetch_related("images"),
            "offers": current_offers(),
            "experiences": Amenity.objects.filter(is_active=True, is_featured=True),
        },
    )


# docs/CONTENT.md, "Draft FAQ". Demo wording until the owner reviews it.
FAQ = [
    (
        _("How can I cancel my booking?"),
        _(
            "Contact the hotel by the listed phone number with the booking reference. Authorized "
            "staff can cancel for free before the arrival date."
        ),
    ),
    (
        _("What payment methods are accepted?"),
        _(
            "Pay at the Hotel or simulated online payment for this demonstration. No real online "
            "charges."
        ),
    ),
    (
        _("How can I access my booking confirmation?"),
        _(
            "Sign in, open My Stays, select your reservation and use Share Confirmation. If "
            "sharing is unsupported the PDF downloads."
        ),
    ),
    (
        _("How do special offers work?"),
        _(
            "Offers apply when all room and date requirements are met, with either payment "
            "method. One offer per reservation."
        ),
    ),
]


def help_page(request):
    hotel = HotelProfile.objects.filter(pk=1).first()
    # tel: links take digits and a leading plus only.
    dial = "".join(c for c in hotel.phone if c.isdigit() or c == "+") if hotel else ""
    return render(request, "core/help.html", {"hotel": hotel, "dial": dial, "faq": FAQ})


def policy(request, kind):
    hotel = HotelProfile.objects.filter(pk=1).first()
    if hotel is None:
        raise Http404
    language = "ar" if (get_language() or "").startswith("ar") else "en"
    text = getattr(hotel, f"{kind}_{language}")
    return render(
        request,
        "core/policy.html",
        {
            "title": _("Terms & Conditions") if kind == "terms" else _("Privacy Policy"),
            "paragraphs": [part for part in text.replace("\r\n", "\n").split("\n\n") if part],
        },
    )


def not_offered(request):
    raise Http404
