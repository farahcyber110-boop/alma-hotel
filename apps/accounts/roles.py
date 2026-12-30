"""The staff role. Super Admin is Django's superuser and needs no group."""

from django.contrib.auth.models import Group, Permission

STAFF_GROUP = "Hotel Staff"

# app label -> permission code names. Rates, offers, settings and accounts are absent on purpose.
STAFF_PERMISSIONS = {
    "bookings": ["view_booking", "cancel_booking", "check_in_out_booking"],
    "payments": ["view_payment", "view_paymentattempt", "record_payment", "record_refund"],
    "rooms": [
        "view_room",
        "change_room",
        "view_roomtype",
        "view_roomblock",
        "add_roomblock",
        "delete_roomblock",
        "view_amenity",
    ],
    "offers": ["view_offer"],
    "accounts": ["view_guest"],
}


def ensure_staff_group():
    """Create the group with its permissions. An existing group is left as the owner set it."""
    group, created = Group.objects.get_or_create(name=STAFF_GROUP)
    if created:
        for app_label, codenames in STAFF_PERMISSIONS.items():
            found = Permission.objects.filter(
                content_type__app_label=app_label, codename__in=codenames
            )
            if found.count() != len(codenames):
                raise LookupError(f"Missing permissions in {app_label}; run migrate first.")
            group.permissions.add(*found)
    return group, created
