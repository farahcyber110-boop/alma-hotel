"""Bookings: everything is read-only, and changes are POST actions through lifecycle.py."""

from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.html import format_html, format_html_join
from django.utils.translation import gettext_lazy as _
from unfold.admin import TabularInline
from unfold.decorators import display
from unfold.widgets import UnfoldAdminTextInputWidget, UnfoldBooleanWidget

from apps.bookings import lifecycle
from apps.bookings.models import Booking, BookingEvent, BookingStatus
from apps.bookings.presentation import payment_line
from apps.core.admin_tools import AlmaModelAdmin, NoWritesMixin


class ConfirmForm(forms.Form):
    pass


class CancelForm(forms.Form):
    reason = forms.CharField(label=_("Reason"), max_length=200, widget=UnfoldAdminTextInputWidget)


class RefundForm(forms.Form):
    handled = forms.BooleanField(
        label=_("The hotel has actually handled this refund."), widget=UnfoldBooleanWidget
    )
    note = forms.CharField(
        label=_("Note"), max_length=200, required=False, widget=UnfoldAdminTextInputWidget
    )


# action -> (permission, label, form, service call)
ACTIONS = {
    lifecycle.CHECK_IN: (
        "bookings.check_in_out_booking",
        _("Check in"),
        ConfirmForm,
        lambda pk, user, data: lifecycle.check_in(pk, user),
    ),
    lifecycle.CHECK_OUT: (
        "bookings.check_in_out_booking",
        _("Check out"),
        ConfirmForm,
        lambda pk, user, data: lifecycle.check_out(pk, user),
    ),
    lifecycle.CANCEL: (
        "bookings.cancel_booking",
        _("Cancel booking"),
        CancelForm,
        lambda pk, user, data: lifecycle.cancel(pk, user, data["reason"]),
    ),
    lifecycle.RECORD_PAYMENT: (
        "payments.record_payment",
        _("Record full payment"),
        ConfirmForm,
        lambda pk, user, data: lifecycle.record_payment(pk, user),
    ),
    lifecycle.RECORD_REFUND: (
        "payments.record_refund",
        _("Record manual refund"),
        RefundForm,
        lambda pk, user, data: lifecycle.record_refund(
            pk, user, data["note"], handled=data["handled"]
        ),
    ),
}


# action -> (icon, button colour)
ACTION_STYLES = {
    lifecycle.CHECK_IN: ("login", "primary"),
    lifecycle.CHECK_OUT: ("logout", "primary"),
    lifecycle.CANCEL: ("cancel", "danger"),
    lifecycle.RECORD_PAYMENT: ("payments", "primary"),
    lifecycle.RECORD_REFUND: ("undo", "default"),
}


# Reasons the system writes itself. Reasons typed by staff are shown as typed.
SYSTEM_REASONS = {
    "Payment recorded at the hotel": _("Payment recorded at the hotel"),
    "Manual refund recorded": _("Manual refund recorded"),
}


def ltr(text):
    """Amounts, times and addresses keep their own order inside an Arabic line."""
    return format_html('<bdi dir="ltr">{}</bdi>', text)


class BookingEventInline(NoWritesMixin, TabularInline):
    model = BookingEvent
    show_title = False  # the row's own values say which it is
    extra = 0
    fields = ("created_at", "previous_status", "new_status", "actor", "reason_text")
    readonly_fields = fields

    @admin.display(description=_("reason"))
    def reason_text(self, event):
        return SYSTEM_REASONS.get(event.reason, event.reason)


def titled(label, base=admin.ChoicesFieldListFilter):
    """A field filter with its own title: booking and payment both have a `status`."""

    class Titled(base):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.title = label

    return Titled


@admin.register(Booking)
class BookingAdmin(NoWritesMixin, AlmaModelAdmin):
    change_form_template = "admin/bookings/booking/change_form.html"
    list_display = (
        "reference",
        "guest_name",
        "room_type",
        "room",
        "check_in",
        "check_out",
        "status_badge",
        "payment_state",
        "total",
    )
    list_filter = (
        ("status", titled(_("Booking status"))),
        ("payment__method", titled(_("Payment method"))),
        ("payment__status", titled(_("Payment status"))),
        ("room_type", titled(_("Room type"), admin.RelatedFieldListFilter)),
        ("check_in", titled(_("Check-in"), admin.DateFieldListFilter)),
    )
    search_fields = ("reference", "guest_name", "guest_email", "guest_phone", "user__email")
    date_hierarchy = "check_in"
    list_select_related = ("room", "room_type", "payment")
    inlines = [BookingEventInline]
    fieldsets = (
        (None, {"fields": ("reference", "status", "room_type", "room", "user", "created_at")}),
        (_("Guest"), {"fields": ("guest_name", "guest_email", "guest_phone", "special_requests")}),
        (_("Stay"), {"fields": ("check_in", "check_out", "guests_count")}),
        (
            _("Price as sold"),
            {
                "fields": (
                    "room_name_en",
                    "nightly_rate",
                    "subtotal",
                    "offer_name_en",
                    "offer_discount_pct",
                    "discount_amount",
                    "total",
                    "currency",
                )
            },
        ),
        (
            _("Payment"),
            {
                "fields": (
                    "payment_method",
                    "payment_state",
                    "payment_times",
                    "refund_details",
                )
            },
        ),
        (_("Acceptance"), {"fields": ("terms_accepted_at", "terms_version", "language_name")}),
    )
    readonly_fields = (
        "payment_method",
        "payment_state",
        "payment_times",
        "refund_details",
        "language_name",
    )

    @display(
        description=_("booking status"),
        ordering="status",
        label={
            BookingStatus.CONFIRMED: "info",
            BookingStatus.CHECKED_IN: "success",
            BookingStatus.CHECKED_OUT: "",
            BookingStatus.CANCELLED: "danger",
        },
    )
    def status_badge(self, booking):
        return booking.status, booking.get_status_display()

    @admin.display(description=_("booking language"))
    def language_name(self, booking):
        return dict(settings.LANGUAGES).get(booking.language, booking.language)

    @admin.display(description=_("Payment method"))
    def payment_method(self, booking):
        return booking.payment.get_method_display()

    @admin.display(description=_("Payment"))
    def payment_state(self, booking):
        label, amount = payment_line(booking)
        return format_html('{} · <bdi dir="ltr">{}</bdi>', label, amount)

    @admin.display(description=_("Paid"))
    def payment_times(self, booking):
        payment = booking.payment
        if not payment.paid_at:
            return "—"
        parts = [f"{payment.paid_at:%Y-%m-%d %H:%M} UTC"]
        if payment.recorded_by:
            parts.append(payment.recorded_by)
        return format_html_join(" · ", "{}", ((ltr(part),) for part in parts))

    @admin.display(description=_("Refund"))
    def refund_details(self, booking):
        payment = booking.payment
        if not payment.refunded_at:
            return "—"
        parts = [
            payment.get_refund_kind_display(),
            ltr(f"{payment.refunded_amount} JOD"),
            ltr(f"{payment.refunded_at:%Y-%m-%d %H:%M} UTC"),
            ltr(payment.refunded_by),
        ]
        if payment.refund_note:
            parts.append(format_html("<bdi>{}</bdi>", payment.refund_note))
        return format_html_join(" · ", "{}", ((part,) for part in parts))

    def _available(self, request, booking):
        return [
            {
                "label": label,
                "url": reverse("admin:bookings_booking_action", args=[booking.pk, name]),
                "icon": ACTION_STYLES[name][0],
                "variant": ACTION_STYLES[name][1],
            }
            for name, (permission, label, _form, _call) in ACTIONS.items()
            if request.user.has_perm(permission)
            and lifecycle.refusal(name, booking, booking.payment) is None
        ]

    def change_view(self, request, object_id, form_url="", extra_context=None):
        booking = self.get_object(request, object_id)
        if booking and self.has_view_permission(request, booking):
            extra_context = {"booking_actions": self._available(request, booking)}
        return super().change_view(request, object_id, form_url, extra_context)

    def get_urls(self):
        extra = [
            path(
                "<int:pk>/do/<slug:action>/",
                self.admin_site.admin_view(self.action_view),  # staff only, CSRF protected
                name="bookings_booking_action",
            )
        ]
        return extra + super().get_urls()

    def action_view(self, request, pk, action):
        """GET asks for confirmation; only POST changes anything."""
        if action not in ACTIONS:
            raise Http404
        permission, label, form_class, call = ACTIONS[action]
        if not (self.has_view_permission(request) and request.user.has_perm(permission)):
            raise PermissionDenied
        booking = self.get_object(request, str(pk))
        if booking is None:
            raise Http404
        back = redirect("admin:bookings_booking_change", booking.pk)
        form = form_class(request.POST if request.method == "POST" else None)
        if request.method == "POST" and form.is_valid():
            try:
                call(booking.pk, request.user, form.cleaned_data)
            except ValidationError as error:
                messages.error(request, " ".join(error.messages))
            else:
                messages.success(request, _("Done: %(action)s.") % {"action": label})
            return back
        refused = lifecycle.refusal(action, booking, booking.payment)
        if refused and request.method == "GET":
            messages.error(request, refused)
            return back
        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "title": f"{label} · {booking.reference}",
            "booking": booking,
            "action_label": label,
            "action_variant": ACTION_STYLES[action][1],
            "form": form,
        }
        return TemplateResponse(request, "admin/bookings/booking/action.html", context)
