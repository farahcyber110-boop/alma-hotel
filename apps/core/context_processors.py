from django.urls import NoReverseMatch, reverse
from django.utils.functional import SimpleLazyObject
from django.utils.translation import gettext_lazy as _

from apps.core.models import HotelProfile

# (url name, label, icon). An item whose page is not built yet renders as text, not a dead link.
PRIMARY = [
    ("home", _("Home"), "house"),
    ("rooms", _("Rooms"), "bed-double"),
    ("offers", _("Offers"), "tag"),
    ("my_bookings", _("My Stays"), "calendar-check"),
    ("account", _("Account"), "user-round"),
]
SECONDARY = [("help", _("Help & Contact")), ("privacy", _("Privacy")), ("terms", _("Terms"))]


# Supporting screens keep their section highlighted.
SECTION = {
    "room_detail": "rooms",
    "select_stay": "rooms",
    "offer_detail": "offers",
    "booking_detail": "my_bookings",
    "profile_edit": "account",
    "password_change": "account",  # nosec B105
}


def _url(name):
    try:
        return reverse(name)
    except NoReverseMatch:
        return None


def _hotel():
    return HotelProfile.objects.filter(pk=1).first()


def footer(request):
    """The hotel's contact details for the guest footer; read only if a page shows them."""
    hotel = SimpleLazyObject(_hotel)
    return {
        "footer_hotel": hotel,
        # tel: links take digits and a leading plus only.
        "footer_dial": SimpleLazyObject(
            lambda: "".join(c for c in hotel.phone if c.isdigit() or c == "+") if hotel else ""
        ),
    }


def navigation(request):
    match = getattr(request, "resolver_match", None)
    current = match.url_name if match else None
    current = SECTION.get(current, current)
    return {
        "nav_primary": [
            {
                "url": _url(name),
                "label": label,
                "icon": f"icons/{icon}.svg",
                "active": name == current,
            }
            for name, label, icon in PRIMARY
        ],
        "nav_secondary": [{"url": _url(name), "label": label} for name, label in SECONDARY],
    }
