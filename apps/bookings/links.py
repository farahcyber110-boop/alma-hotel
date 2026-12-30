"""Query strings and form values that carry the stay between discovery pages."""

from urllib.parse import urlencode

from django.urls import reverse

STAY_FIELDS = ("check_in", "check_out", "guests")


def rooms_url(stay=None, offer_slug=None):
    query = {}
    if stay:
        query = {
            "check_in": stay.check_in.isoformat(),
            "check_out": stay.check_out.isoformat(),
            "guests": stay.guests,
        }
    if offer_slug:
        query["offer"] = offer_slug
    url = reverse("rooms")
    return f"{url}?{urlencode(query)}" if query else url


def stay_initial(params, stay):
    """Form values: what the address carries (kept over a language switch), else the stay."""
    return {
        name: params.get(name) or str(getattr(stay, name)) if stay else params.get(name, "")
        for name in STAY_FIELDS
    }
