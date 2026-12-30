from django.contrib import admin

from apps.accounts.admin import SuperuserOnlyMixin
from apps.core.admin_tools import AlmaModelAdmin
from apps.core.models import HotelProfile


@admin.register(HotelProfile)
class HotelProfileAdmin(SuperuserOnlyMixin, AlmaModelAdmin):
    """Contact details and policy texts. One row: it cannot be added to or deleted."""

    readonly_fields = ("terms_version",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        # A new wording needs a new version, so acceptance can be traced to it.
        if {"terms_en", "terms_ar"} & set(form.changed_data):
            obj.terms_version += 1
        super().save_model(request, obj, form, change)
