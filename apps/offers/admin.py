"""Changing an offer affects new quotes only; confirmed bookings keep their snapshot."""

from django import forms
from django.contrib import admin

from apps.core.admin_tools import AlmaModelAdmin, SuperuserWritesMixin, validate_photo
from apps.offers.models import Offer


class OfferForm(forms.ModelForm):
    def clean_image(self):
        return validate_photo(self.cleaned_data.get("image"))


@admin.register(Offer)
class OfferAdmin(SuperuserWritesMixin, AlmaModelAdmin):
    """Deactivate instead of deleting: bookings keep pointing here."""

    form = OfferForm
    list_display = ("title_en", "discount_pct", "minimum_nights", "advance_days", "is_active")
    list_filter = ("is_active",)
    search_fields = ("title_en", "title_ar")
    filter_horizontal = ("eligible_room_types",)

    def get_readonly_fields(self, request, obj=None):
        return ("slug",) if obj else ()

    def has_delete_permission(self, request, obj=None):
        return False
