"""Look and sidebar of the staff admin (django-unfold). Presentation only: access is Django's."""

from django.contrib import admin
from django.templatetags.static import static
from django.urls import reverse, reverse_lazy
from django.utils.text import capfirst
from django.utils.translation import gettext_lazy as _

# Sidebar groups follow the staff's work: (title, [(model, icon), ...]).
WORKFLOWS = [
    (
        _("Front desk"),
        [("bookings.booking", "book_online"), ("accounts.guest", "person")],
    ),
    (
        _("Payments"),
        [("payments.payment", "payments"), ("payments.paymentattempt", "receipt_long")],
    ),
    (
        _("Rooms"),
        [
            ("rooms.room", "meeting_room"),
            ("rooms.roomblock", "construction"),
            ("rooms.roomtype", "bed"),
            ("rooms.amenity", "spa"),
        ],
    ),
    (_("Offers"), [("offers.offer", "sell")]),
    (
        _("Hotel settings and access"),
        [
            ("core.hotelprofile", "settings"),
            ("accounts.user", "badge"),
            ("auth.group", "group"),
        ],
    ),
]


def navigation(request):
    """Only the lists this account may open, taken from Django's own permission-filtered menu."""
    allowed = {
        model["model"]._meta.label_lower: model
        for app in admin.site.get_app_list(request)
        for model in app["models"]
        if model.get("admin_url")
    }
    groups = [
        {
            "items": [
                {"title": _("Overview"), "icon": "home", "link": reverse("admin:index")},
            ]
        }
    ]
    for title, entries in WORKFLOWS:
        items = [
            {
                "title": capfirst(allowed[label]["name"]),
                "icon": icon,
                "link": allowed[label]["admin_url"],
            }
            for label, icon in entries
            if label in allowed
        ]
        if items:
            groups.append({"title": title, "separator": True, "items": items})
    return groups


def stylesheet(request):
    return static("admin-brand.css")


def accessibility_script(request):
    return static("admin-a11y.js")


# ALMA's ivory, beige, espresso and muted gold, as the scales the theme expects.
UNFOLD = {
    "SITE_TITLE": _("ALMA Admin"),
    "SITE_HEADER": _("ALMA Hotel Amman"),
    "SITE_SYMBOL": "hotel",
    "SITE_URL": "/",
    "THEME": "light",
    "BORDER_RADIUS": "8px",
    "STYLES": ["apps.core.admin_theme.stylesheet"],
    "SCRIPTS": ["apps.core.admin_theme.accessibility_script"],
    "COLORS": {
        "base": {
            "50": "#f8f6f0",
            "100": "#f0ebe1",
            "200": "#e3dacb",
            "300": "#d8c9b5",
            "400": "#a2978a",
            "500": "#6b6157",
            "600": "#544a42",
            "700": "#43392f",
            "800": "#332b26",
            "900": "#231d19",
            "950": "#17130f",
        },
        "primary": {
            "50": "#f5f2eb",
            "100": "#e9e0d1",
            "200": "#d8c9b5",
            "300": "#cab58a",
            "400": "#b49a65",
            "500": "#8a6d39",
            "600": "#5c4a30",
            "700": "#332b26",
            "800": "#2a231f",
            "900": "#211c18",
            "950": "#17130f",
        },
    },
    "SIDEBAR": {
        "show_search": False,
        "show_all_applications": False,
        "navigation": "apps.core.admin_theme.navigation",
    },
    "DASHBOARD_CALLBACK": None,
    "LOGIN": {"redirect_after": reverse_lazy("admin:index")},
}
