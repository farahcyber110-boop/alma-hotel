"""Checkout, Payment, Confirmation and the PDF. The rules live in services.py."""

from datetime import date, datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods

from apps.bookings import checkout, draft, services
from apps.bookings.forms import CheckoutForm
from apps.bookings.models import Booking, BookingStatus
from apps.bookings.pdf import confirmation_pdf
from apps.bookings.presentation import nights_text, payment_line
from apps.bookings.quotes import build_quote
from apps.core.models import HotelProfile
from apps.payments.models import Payment
from apps.rooms.models import RoomType
from apps.rooms.stay import Stay

SEEN_SALT = "alma.seen"


def _current_quote(request):
    """(quote, None) for a bookable draft, else (None, where to send the guest)."""
    saved = draft.load(request.session)
    room_type = (
        RoomType.objects.prefetch_related("images")
        .filter(slug=saved.room_type, is_active=True)
        .first()
    )
    if room_type is None:
        messages.warning(request, _("Choose a room and your dates first."))
        return None, redirect("rooms")
    stay_page = redirect("select_stay", slug=room_type.slug)
    if saved.stay is None:
        messages.warning(request, _("Choose a room and your dates first."))
        return None, stay_page
    quote = build_quote(room_type, saved.stay, saved.offer)
    # Select Your Stay explains what is wrong and offers the way out.
    return (quote, None) if quote.is_bookable else (None, stay_page)


def _terms_version():
    profile = HotelProfile.objects.filter(pk=1).first()
    if profile is None:
        raise Http404("Hotel settings are not set up.")
    return profile.terms_version


def _summary(quote):
    return {
        "quote": quote,
        "room": quote.room_type,
        "cover": next((i for i in quote.room_type.images.all() if i.is_cover), None),
        "nights_text": nights_text(quote.stay.nights),
        "stay_url": reverse("select_stay", args=[quote.room_type.slug]),
    }


@sensitive_post_parameters(*checkout.GUEST_FIELDS)
@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def checkout_view(request):
    quote, elsewhere = _current_quote(request)
    if elsewhere:
        return elsewhere
    snapshot = checkout.quote_snapshot(quote, _terms_version())
    saved = checkout.load(request.session, request.user)
    user = request.user
    initial = (
        saved["guest"]
        if saved
        else {"guest_name": user.full_name, "guest_email": user.email, "guest_phone": user.phone}
    )
    form = CheckoutForm(initial=initial)
    changed = False

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        try:
            seen = signing.loads(request.POST.get("seen", ""), salt=SEEN_SALT)
        except signing.BadSignature:
            seen = None
        if form.is_valid():
            guest = {name: form.cleaned_data[name] for name in checkout.GUEST_FIELDS}
            if seen == snapshot:
                checkout.save(request.session, user, guest, snapshot, timezone.now())
                return redirect("payment")
            # Show the new facts and ask again; acceptance starts over.
            changed = True
            form = CheckoutForm(initial=guest)

    return render(
        request,
        "bookings/checkout.html",
        {
            **_summary(quote),
            "form": form,
            "changed": changed,
            "seen": signing.dumps(snapshot, salt=SEEN_SALT),
            "back_url": reverse("select_stay", args=[quote.room_type.slug]),
        },
    )


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def payment_view(request):
    if request.method == "POST":
        return _confirm(request)
    return _payment_page(request)


def _payment_page(request, *, method=Payment.Method.PAY_AT_HOTEL, failed=False):
    data = checkout.load(request.session, request.user)
    if data is None:
        messages.warning(request, _("Review your details before payment."))
        return redirect("checkout")
    quote, elsewhere = _current_quote(request)
    if elsewhere:
        return elsewhere
    if checkout.quote_snapshot(quote, _terms_version()) != data["quote"]:
        messages.warning(
            request, _("Your stay, the price or the terms changed. Review and continue again.")
        )
        return redirect("checkout")
    token = checkout.payment_token(request.session, request.user)
    key = checkout.read_token(token)["k"]
    return render(
        request,
        "bookings/payment.html",
        {
            **_summary(quote),
            "token": token,
            "attempt_id": checkout.attempt_id(key, services.next_attempt_number(key)),
            "method": method,
            "failed": failed,
            "zero": 0,
            "back_url": reverse("checkout"),
        },
    )


def _session_context(request):
    """What the session says is being booked, or None."""
    data = checkout.load(request.session, request.user)
    saved = draft.load(request.session)
    if data is None or saved.stay is None:
        return None
    room_type = RoomType.objects.filter(slug=saved.room_type).first()
    if room_type is None:
        return None
    stay: Stay = saved.stay
    return services.Context(
        stay_choice=(
            room_type.pk,
            date.isoformat(stay.check_in),
            date.isoformat(stay.check_out),
            stay.guests,
            saved.offer.mode,
            saved.offer.slug,
        ),
        guest=data["guest"],
        accepted_at=datetime.fromisoformat(data["accepted_at"]),
    )


def _confirm(request):
    payload = checkout.read_token(request.POST.get("token"))
    method = request.POST.get("method", "")
    outcome = services.confirm_booking(
        request.user,
        token=payload,
        method=method,
        attempt_id=request.POST.get("attempt_id", ""),
        context=_session_context(request),
        language=request.LANGUAGE_CODE,
    )
    kind = outcome.kind

    if kind in (services.CONFIRMED, services.EXISTING, services.EXISTING_CANCELLED):
        data = checkout.load(request.session, request.user)
        # A replayed old form must not wipe the next checkout.
        if data and data["key"] == outcome.booking.idempotency_key:
            checkout.clear(request.session)
            draft.clear(request.session)
        return redirect("confirmation", reference=outcome.booking.reference)
    if kind == services.PAYMENT_FAILED:
        return _payment_page(request, method=method, failed=True)

    if kind == services.UNAVAILABLE:
        messages.warning(request, _("That room has just been taken for these dates."))
    elif kind == services.CHANGED:
        messages.warning(
            request,
            _("Your stay, the price or the terms changed. Review and continue again."),
        )
    else:
        if kind in (services.DIFFERENT, services.REJECTED):
            checkout.drop_key(request.session, request.user)
        messages.warning(
            request,
            _("This request could not be completed. Review your booking and try again."),
        )
    if kind == services.UNAVAILABLE or outcome.detail in ("chosen_offer", "dates", "room"):
        saved = draft.load(request.session)
        # A room type switched off meanwhile has no stay page any more.
        if RoomType.objects.filter(slug=saved.room_type, is_active=True).exists():
            return redirect("select_stay", slug=saved.room_type)
        return redirect("rooms")
    return redirect("checkout")


@never_cache
@login_required
@require_GET
def confirmation_view(request, reference):
    """Read only: reloading shows the same booking."""
    booking = get_object_or_404(
        Booking.objects.select_related("payment", "room_type"),
        reference=reference,
        user=request.user,
    )
    if booking.status == BookingStatus.CANCELLED:
        return redirect("booking_detail", reference=booking.reference)
    label, amount = payment_line(booking)
    return render(
        request,
        "bookings/confirmation.html",
        {
            "booking": booking,
            "cover": booking.room_type.images.filter(is_cover=True).first(),
            "nights": (booking.check_out - booking.check_in).days,
            "payment_label": label,
            "payment_amount": amount,
        },
    )


@never_cache
@login_required
@require_GET
def confirmation_file(request, reference):
    """The owner's PDF. Everyone else, and every cancelled booking, gets 404."""
    booking = get_object_or_404(
        Booking.objects.select_related("payment").exclude(status=BookingStatus.CANCELLED),
        reference=reference,
        user=request.user,
    )
    response = HttpResponse(confirmation_pdf(booking), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{booking.reference}.pdf"'
    return response
