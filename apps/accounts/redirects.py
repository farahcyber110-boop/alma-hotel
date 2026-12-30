"""Where a guest may be sent after signing in: an allow-list of local pages."""

from urllib.parse import urlsplit

from django.urls import Resolver404, resolve, reverse
from django.utils.http import url_has_allowed_host_and_scheme

ALLOWED = {
    "home",
    "rooms",
    "room_detail",
    "select_stay",
    "offers",
    "offer_detail",
    "help",
    "terms",
    "privacy",
    "account",
    "profile_edit",
    "password_change",
    "checkout",
    "payment",
    "confirmation",
    "my_bookings",
    "booking_detail",
}


def safe_next(request, fallback="home"):
    target = request.POST.get("next") or request.GET.get("next") or ""
    if url_has_allowed_host_and_scheme(target, allowed_hosts=None):
        try:
            if resolve(urlsplit(target).path).url_name in ALLOWED:
                return target
        except Resolver404:
            pass
    return reverse(fallback)
