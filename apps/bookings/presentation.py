"""How a stored booking reads, shared by the confirmation page and the PDF.

Everything comes from the booking's own snapshots, never from today's rooms, offers or account.
"""

from django.utils.formats import date_format
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from apps.bookings.models import BookingStatus
from apps.core.money import format_jod
from apps.core.templatetags.alma import tr
from apps.payments.models import Payment


def payment_line(booking):
    """The label and amount that say where the money stands."""
    payment = booking.payment
    cancelled = booking.status == BookingStatus.CANCELLED
    if payment.status == Payment.Status.UNPAID:
        if cancelled:
            return _("No payment due"), format_jod(0)
        return _("Total due at hotel"), format_jod(payment.amount)
    if payment.status == Payment.Status.REFUNDED:
        if payment.refund_kind == Payment.RefundKind.MANUAL:
            return _("Refunded by the hotel"), format_jod(payment.amount)
        return _("Refunded (demo)"), format_jod(payment.amount)
    if cancelled and payment.method == Payment.Method.PAY_AT_HOTEL:
        return _("Manual refund pending"), format_jod(payment.amount)
    if payment.method == Payment.Method.ONLINE_SIMULATION:
        return _("Paid (Demo)"), format_jod(payment.amount)
    return _("Paid at the hotel"), format_jod(payment.amount)


def confirmation_rows(booking):
    """(label, value) pairs in the active language. Empty entries are left out."""
    nights = (booking.check_out - booking.check_in).days
    paid_label, paid_amount = payment_line(booking)
    rows = [
        (_("Booking reference"), booking.reference),
        (_("Status"), booking.get_status_display()),
        (_("Full name"), booking.guest_name),
        (_("Email"), booking.guest_email),
        (_("Phone number"), booking.guest_phone),
        (_("Room"), tr(booking, "room_name")),
        (_("Check-in"), date_format(booking.check_in, "D, j M Y")),
        (_("Check-out"), date_format(booking.check_out, "D, j M Y")),
        (_("Nights"), str(nights)),
        (_("Guests"), str(booking.guests_count)),
        (_("Nightly rate"), format_jod(booking.nightly_rate)),
        (_("Subtotal"), format_jod(booking.subtotal)),
    ]
    if booking.offer_id:
        rows += [
            (_("Offer"), tr(booking, "offer_name")),
            (_("Discount"), f"- {format_jod(booking.discount_amount)}"),
        ]
    rows += [
        (_("Total"), format_jod(booking.total)),
        (_("Payment method"), booking.payment.get_method_display()),
        (paid_label, paid_amount),
    ]
    if booking.special_requests:
        rows.append((_("Special requests"), booking.special_requests))
    return rows


def nights_text(nights):
    return ngettext("%(count)s night", "%(count)s nights", nights) % {"count": nights}
