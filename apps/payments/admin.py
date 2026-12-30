"""Payments and attempts are read-only here; the actions live on the booking."""

from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from unfold.decorators import display

from apps.core.admin_tools import AlmaModelAdmin, NoWritesMixin
from apps.payments.models import Payment, PaymentAttempt
from apps.payments.services import DECLINED


def booking_link(booking):
    url = reverse("admin:bookings_booking_change", args=[booking.pk])
    return format_html('<a href="{}">{}</a>', url, booking.reference)


@admin.register(Payment)
class PaymentAdmin(NoWritesMixin, AlmaModelAdmin):
    list_display = (
        "booking_reference",
        "method",
        "status_badge",
        "amount",
        "paid_at",
        "refund_kind",
    )
    list_display_links = ("method",)  # the reference is already a link, to the booking
    list_filter = ("method", "status", "refund_kind", ("paid_at", admin.DateFieldListFilter))
    search_fields = ("booking__reference", "booking__guest_name", "booking__guest_email")
    list_select_related = ("booking",)

    @display(
        description=_("payment status"),
        ordering="status",
        label={
            Payment.Status.UNPAID: "warning",
            Payment.Status.PAID: "success",
            Payment.Status.REFUNDED: "info",
        },
    )
    def status_badge(self, payment):
        return payment.status, payment.get_status_display()

    @admin.display(description=_("booking"), ordering="booking__reference")
    def booking_reference(self, payment):
        return booking_link(payment.booking)


@admin.register(PaymentAttempt)
class PaymentAttemptAdmin(NoWritesMixin, AlmaModelAdmin):
    list_display = ("created_at", "user", "attempt_number", "outcome", "reason_text", "amount")
    list_filter = ("outcome", ("created_at", admin.DateFieldListFilter))
    search_fields = ("user__email", "payment__booking__reference")
    list_select_related = ("user",)
    exclude = ("attempt_id", "idempotency_key", "reason_code")  # tokens, and a code shown as text
    readonly_fields = ("reason_text",)

    @admin.display(description=_("reason"))
    def reason_text(self, attempt):
        if attempt.reason_code == DECLINED:
            return _("Simulated decline")
        return attempt.reason_code or "—"
