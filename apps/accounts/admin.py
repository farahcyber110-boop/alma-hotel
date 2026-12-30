from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin as DjangoGroupAdmin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils.html import format_html, format_html_join
from django.utils.translation import gettext_lazy as _
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from apps.core.admin_tools import AlmaModelAdmin, TranslatedPermissionsMixin

from .models import Guest, User


class AlmaUserChangeForm(UserChangeForm):
    class Meta:
        model = User
        fields = "__all__"


class AlmaUserCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("email", "full_name")


class SuperuserOnlyMixin:
    """Accounts and groups grant access, so model permissions alone must not open them."""

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


admin.site.unregister(Group)


@admin.register(Group)
class GroupAdmin(TranslatedPermissionsMixin, SuperuserOnlyMixin, DjangoGroupAdmin, AlmaModelAdmin):
    pass


@admin.register(User)
class UserAdmin(TranslatedPermissionsMixin, SuperuserOnlyMixin, DjangoUserAdmin, AlmaModelAdmin):
    form = AlmaUserChangeForm
    add_form = AlmaUserCreationForm
    change_password_form = AdminPasswordChangeForm
    ordering = ("email",)
    list_display = ("email", "full_name", "is_staff", "is_active")
    search_fields = ("email", "full_name")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (_("Profile"), {"fields": ("full_name", "phone")}),
        (
            _("Permissions"),
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        (_("Important dates"), {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"fields": ("email", "full_name", "usable_password", "password1", "password2")}),
    )

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        # The split date and time boxes have no label of their own.
        for name in ("last_login", "date_joined"):
            if field := form.base_fields.get(name):
                for widget, part in zip(field.widget.widgets, (_("Date"), _("Time")), strict=True):
                    widget.attrs["aria-label"] = f"{field.label}: {part}"
        return form


@admin.register(Guest)
class GuestAdmin(AlmaModelAdmin):
    """Guest contact details and their bookings. Only Super Admin edits or deactivates.

    No password, permission or staff field is offered here, and nothing is deleted.
    """

    list_display = ("email", "full_name", "phone", "is_active", "date_joined")
    list_filter = ("is_active",)
    search_fields = ("email", "full_name", "phone")
    ordering = ("email",)
    fields = ("email", "full_name", "phone", "is_active", "date_joined", "booking_list")
    readonly_fields = ("email", "date_joined", "booking_list")
    actions = None

    def get_queryset(self, request):
        return super().get_queryset(request).filter(is_staff=False, is_superuser=False)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description=_("bookings"))
    def booking_list(self, guest):
        return (
            format_html_join(
                format_html("<br>"),
                '<a href="{}">{}</a> · {} → {} · {}',
                (
                    (
                        reverse("admin:bookings_booking_change", args=[b.pk]),
                        b.reference,
                        b.check_in,
                        b.check_out,
                        b.get_status_display(),
                    )
                    for b in guest.bookings.all()
                ),
            )
            or "—"
        )
