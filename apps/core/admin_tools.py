"""Small rules shared by the admin modules."""

from django.apps import apps
from django.contrib.admin.widgets import RelatedFieldWidgetWrapper
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin

PHOTO_FORMATS = {"JPEG", "PNG", "WEBP"}
PHOTO_LIMIT = 5 * 1024 * 1024
# A small file can still decode to an enormous picture, which guests' phones would have to load.
PHOTO_PIXELS = 6000 * 6000


STANDARD_ACTIONS = {
    "add": _("Can add %(name)s"),
    "change": _("Can change %(name)s"),
    "delete": _("Can delete %(name)s"),
    "view": _("Can view %(name)s"),
}
OWN_ACTIONS = {
    "cancel_booking": _("Can cancel a booking"),
    "check_in_out_booking": _("Can check guests in and out"),
    "record_payment": _("Can record a payment at the hotel"),
    "record_refund": _("Can record a manual refund"),
}


def permission_label(permission):
    """A permission's name in the reader's language: Django stores it in English only."""
    content_type = permission.content_type
    model = content_type.model_class()
    if model is None:
        return str(permission)
    action = permission.codename.removesuffix(f"_{content_type.model}")
    if permission.codename in OWN_ACTIONS:
        text = OWN_ACTIONS[permission.codename]
    elif action in STANDARD_ACTIONS:
        text = STANDARD_ACTIONS[action] % {"name": model._meta.verbose_name}
    else:
        text = permission.name
    return f"{apps.get_app_config(content_type.app_label).verbose_name} | {text}"


def _refuse_frames(request, response):
    """The theme lets any admin page sit in a same-site frame. Only its pop-up forms need that,
    so elsewhere the header is removed and the site-wide DENY applies again."""
    if "_popup" not in request.GET and "_popup" not in request.POST:
        del response["X-Frame-Options"]
    return response


class AlmaModelAdmin(ModelAdmin):
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if field and isinstance(field.widget, RelatedFieldWidgetWrapper):
            field.widget.template_name = "alma/related_widget_wrapper.html"
        # The theme's photo input, with a name on its download link.
        elif field and getattr(field.widget, "template_name", "").endswith(
            "/clearable_file_input.html"
        ):
            field.widget.template_name = "alma/image_input.html"
        return field

    def changelist_view(self, request, extra_context=None):
        return _refuse_frames(request, super().changelist_view(request, extra_context))

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        response = super().changeform_view(request, object_id, form_url, extra_context)
        return _refuse_frames(request, response)


class TranslatedPermissionsMixin:
    def formfield_for_manytomany(self, db_field, request=None, **kwargs):
        field = super().formfield_for_manytomany(db_field, request, **kwargs)
        if db_field.name in ("permissions", "user_permissions"):
            field.label_from_instance = permission_label
        return field


class SuperuserWritesMixin:
    """Staff with the view permission may look; only Super Admin changes."""

    def has_add_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


class NoWritesMixin:
    """A record of what happened: it is never added, edited or deleted by hand."""

    actions = None

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


def validate_photo(upload):
    """Check a new upload's size and actual format. Django has already opened it as an image."""
    if not isinstance(upload, UploadedFile):
        return upload
    if upload.size > PHOTO_LIMIT:
        raise ValidationError(_("Choose an image of 5 MB or less."))
    if upload.image.format not in PHOTO_FORMATS:
        raise ValidationError(_("Choose a JPEG, PNG or WebP image."))
    width, height = upload.image.size
    if width * height > PHOTO_PIXELS:
        raise ValidationError(_("Choose an image no larger than 6000 × 6000 pixels."))
    return upload
