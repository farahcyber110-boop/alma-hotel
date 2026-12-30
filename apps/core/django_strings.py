"""Admin texts that ship with Django or django-unfold without an Arabic translation.

Listed here so that `makemessages` keeps them in our catalog, which overrides Django's.
Nothing imports this module. The picker widget's texts are in locale/ar/.../djangojs.po.
"""

from django.utils.translation import gettext_lazy as _

STRINGS = (
    _("Password-based authentication"),
    _("Enabled"),
    _("Disabled"),
    _(
        "Whether the user will be able to authenticate using a password or not. If disabled, they "
        "may still be able to authenticate using other backends, such as Single Sign-On or LDAP."
    ),
    _("Reset password"),
    _("Raw passwords are not stored, so there is no way to see the user’s password."),
    _("salt"),
    _("hash"),
    # django-unfold
    _("Select record"),
    _("Invalid filter has been entered."),
    _("Select value"),
    _("Select action to run"),
    _("Run"),
    _(
        "Raw passwords are not stored, so there is no way to see this user’s password, but "
        'you can change the password using <a href="{}" class="text-primary-600 '
        'dark:text-primary-500">this form</a>.'
    ),
    _(
        "Deleting the %(object_name)s “%(escaped_object)s” would result in deleting "
        "related objects, but your account doesn't have permission to delete the following "
        "types of objects:"
    ),
    _(
        "Deleting the %(object_name)s “%(escaped_object)s” would require deleting the "
        "following protected related objects:"
    ),
    _(
        "Are you sure you want to delete the %(object_name)s “%(escaped_object)s”? All of "
        "the following related items will be deleted:"
    ),
    _("Welcome back to"),
    _("Welcome"),
    _("Type to search"),
    _("You have been successfully logged out from the administration"),
    _("True"),
    _("False"),
    _("Apply Filters"),
    _("Filters"),
    _("Reset filters"),
    _("No results found"),
    _("This page yielded into no results."),
    _("No data"),
    _("Submit"),
    _("General"),
    _("This item will be deleted."),
    _("Click to cancel"),
    _("Image preview"),
    _("Click to download"),
    _("Return to site"),
    _("Choose file to upload"),
    _("Toggle password visibility"),
    _("Toggle sidebar"),
)
