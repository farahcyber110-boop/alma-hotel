"""Inventory. Every write that changes what can be sold takes the room type lock.

The admin saves a form inside one transaction, so a lock taken while validating is still held
when the row is written.
"""

from django import forms
from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import TabularInline

from apps.core.admin_tools import AlmaModelAdmin, SuperuserWritesMixin, validate_photo
from apps.rooms import services
from apps.rooms.models import Amenity, Room, RoomBlock, RoomImage, RoomType


class RoomImageForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            # In a table the column heading is not tied to each box.
            field.widget.attrs.setdefault("aria-label", field.label)
        if "image" in self.fields:
            self.fields["image"].widget.template_name = "alma/file_input.html"

    def clean_image(self):
        return validate_photo(self.cleaned_data.get("image"))

    def _get_validation_exclusions(self):
        # "One cover" is checked for the whole set below, so the cover can be moved in one save.
        return super()._get_validation_exclusions() | {"is_cover"}


class RoomImageFormSet(forms.BaseInlineFormSet):
    def add_fields(self, form, index):
        super().add_fields(form, index)
        if "DELETE" in form.fields:
            form.fields["DELETE"].widget.attrs["aria-label"] = _("Delete photo")

    def clean(self):
        super().clean()
        covers = [
            f
            for f in self.forms
            if f.cleaned_data.get("is_cover") and not f.cleaned_data.get("DELETE")
        ]
        if len(covers) > 1:
            raise forms.ValidationError(_("Choose only one cover photo."))


class RoomImageInline(SuperuserWritesMixin, TabularInline):
    model = RoomImage
    show_title = False  # the row's own values say which it is
    form = RoomImageForm
    formset = RoomImageFormSet
    extra = 0
    fields = ("image", "alt_en", "alt_ar", "display_order", "is_cover")


@admin.register(RoomType)
class RoomTypeAdmin(SuperuserWritesMixin, AlmaModelAdmin):
    """Deactivate instead of deleting: bookings keep pointing here."""

    list_display = ("name_en", "nightly_price", "max_guests", "area_sqm", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name_en", "name_ar")
    filter_horizontal = ("amenities",)
    inlines = [RoomImageInline]

    def get_readonly_fields(self, request, obj=None):
        return ("slug",) if obj else ()

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        if change:
            services.lock_room_types(obj.pk)
        super().save_model(request, obj, form, change)

    def save_formset(self, request, form, formset, change):
        if formset.model is RoomImage:
            # Clear the old cover first, or the database sees two for a moment.
            RoomImage.objects.filter(room_type=form.instance).update(is_cover=False)
            for image_form in formset.forms:
                if image_form.instance.pk and image_form.cleaned_data.get("is_cover"):
                    RoomImage.objects.filter(pk=image_form.instance.pk).update(is_cover=True)
        super().save_formset(request, form, formset, change)


class RoomForm(forms.ModelForm):
    def clean(self):
        data = super().clean()
        room_type = data.get("room_type") or getattr(self.instance, "room_type", None)
        if room_type is None:
            return data
        if self.instance.pk:
            active = data.get("is_active", self.instance.is_active)
            services.check_room_change(self.instance.pk, room_type.pk, active)
        else:
            services.lock_room_types(room_type.pk)
        return data


@admin.register(Room)
class RoomAdmin(AlmaModelAdmin):
    """Staff switch a room on or off; only Super Admin adds or moves one."""

    form = RoomForm
    list_display = ("room_number", "room_type", "is_active")
    list_filter = ("room_type", "is_active")
    search_fields = ("room_number",)
    actions = None

    def get_readonly_fields(self, request, obj=None):
        return () if request.user.is_superuser else ("room_number", "room_type")

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return False


class RoomBlockForm(forms.ModelForm):
    def clean(self):
        data = super().clean()
        room, start, end = data.get("room"), data.get("start_date"), data.get("end_date")
        if room and start and end:
            if end <= start:
                raise forms.ValidationError(_("The end date must be after the start date."))
            services.check_room_block(room, start, end)
        return data


@admin.register(RoomBlock)
class RoomBlockAdmin(AlmaModelAdmin):
    """Added or lifted, never edited, so a block cannot slide over a sold night."""

    form = RoomBlockForm
    list_display = ("room", "start_date", "end_date", "reason", "created_by")
    list_filter = ("room__room_type", "start_date")
    search_fields = ("room__room_number", "reason")
    fields = ("room", "start_date", "end_date", "reason")
    actions = None

    def has_change_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def delete_model(self, request, obj):
        services.delete_room_block(obj)


class AmenityForm(forms.ModelForm):
    def clean_image(self):
        return validate_photo(self.cleaned_data.get("image"))


@admin.register(Amenity)
class AmenityAdmin(SuperuserWritesMixin, AlmaModelAdmin):
    form = AmenityForm
    list_display = ("title_en", "icon", "is_featured", "is_active")
    list_filter = ("is_featured", "is_active")
    search_fields = ("title_en", "title_ar")
