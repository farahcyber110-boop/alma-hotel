from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateRangeField, RangeOperators
from django.db import models
from django.db.models import F, Func, Q, Value
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel

MONEY = {"max_digits": 12, "decimal_places": 3}


class BookingStatus(models.TextChoices):
    """No pending or expired state: a booking exists only once it is confirmed."""

    CONFIRMED = "confirmed", _("Confirmed")
    CHECKED_IN = "checked_in", _("Checked-in")
    CHECKED_OUT = "checked_out", _("Checked-out")
    CANCELLED = "cancelled", _("Cancelled")


class Booking(TimeStampedModel):
    reference = models.CharField(max_length=20, unique=True, verbose_name=_("booking reference"))
    idempotency_key = models.CharField(max_length=64, unique=True)
    request_fingerprint = models.CharField(max_length=64)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="bookings",
        verbose_name=_("account"),
    )
    room = models.ForeignKey(
        "rooms.Room", on_delete=models.PROTECT, related_name="bookings", verbose_name=_("room")
    )
    room_type = models.ForeignKey(
        "rooms.RoomType",
        on_delete=models.PROTECT,
        related_name="bookings",
        verbose_name=_("room type"),
    )
    offer = models.ForeignKey(
        "offers.Offer",
        on_delete=models.PROTECT,
        related_name="bookings",
        null=True,
        blank=True,
        verbose_name=_("offer"),
    )

    check_in = models.DateField(verbose_name=_("check-in date"))
    check_out = models.DateField(verbose_name=_("check-out date"))
    guests_count = models.PositiveSmallIntegerField(verbose_name=_("guests"))

    # Snapshots: what was sold, unaffected by later edits to rooms, offers or the account.
    guest_name = models.CharField(max_length=150, verbose_name=_("guest name"))
    guest_email = models.EmailField(verbose_name=_("guest email"))
    guest_phone = models.CharField(max_length=32, verbose_name=_("guest phone"))
    special_requests = models.CharField(
        max_length=500, blank=True, verbose_name=_("special requests")
    )
    room_name_en = models.CharField(max_length=80, verbose_name=_("room name (English)"))
    room_name_ar = models.CharField(max_length=80, verbose_name=_("room name (Arabic)"))
    bed_en = models.CharField(max_length=80, verbose_name=_("bed (English)"))
    bed_ar = models.CharField(max_length=80, verbose_name=_("bed (Arabic)"))
    area_sqm = models.PositiveSmallIntegerField(verbose_name=_("area (m²)"))
    offer_name_en = models.CharField(
        max_length=100, blank=True, verbose_name=_("offer name (English)")
    )
    offer_name_ar = models.CharField(
        max_length=100, blank=True, verbose_name=_("offer name (Arabic)")
    )
    offer_discount_pct = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True, verbose_name=_("offer discount (%)")
    )

    nightly_rate = models.DecimalField(**MONEY, verbose_name=_("nightly rate"))
    subtotal = models.DecimalField(**MONEY, verbose_name=_("subtotal"))
    discount_amount = models.DecimalField(**MONEY, verbose_name=_("discount"))
    total = models.DecimalField(**MONEY, verbose_name=_("total"))
    currency = models.CharField(max_length=3, default="JOD", verbose_name=_("currency"))

    status = models.CharField(
        max_length=12,
        choices=BookingStatus.choices,
        default=BookingStatus.CONFIRMED,
        verbose_name=_("booking status"),
    )
    terms_accepted_at = models.DateTimeField(verbose_name=_("terms accepted at"))
    terms_version = models.PositiveIntegerField(verbose_name=_("terms version"))
    language = models.CharField(max_length=2, verbose_name=_("booking language"))

    class Meta:
        verbose_name = _("booking")
        verbose_name_plural = _("bookings")
        ordering = ["-check_in", "-id"]
        permissions = [
            ("cancel_booking", "Can cancel a booking"),
            ("check_in_out_booking", "Can check guests in and out"),
        ]
        indexes = [
            models.Index(fields=["user", "check_in"], name="booking_user_checkin_idx"),
            models.Index(fields=["status", "check_in"], name="booking_status_checkin_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(check_out__gt=F("check_in")), name="booking_checkout_after_checkin"
            ),
            models.CheckConstraint(condition=Q(guests_count__gte=1), name="booking_guests_min"),
            models.CheckConstraint(
                condition=Q(nightly_rate__gte=0)
                & Q(subtotal__gte=0)
                & Q(discount_amount__gte=0)
                & Q(total__gte=0),
                name="booking_money_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(discount_amount__lte=F("subtotal")),
                name="booking_discount_within_subtotal",
            ),
            models.CheckConstraint(
                condition=Q(total=F("subtotal") - F("discount_amount")),
                name="booking_total_matches",
            ),
            models.CheckConstraint(condition=Q(currency="JOD"), name="booking_currency_jod"),
            # One physical room cannot be sold twice over [check_in, check_out).
            # Only cancellation releases nights; checked-out stays keep theirs.
            ExclusionConstraint(
                name="booking_room_no_overlap",
                expressions=[
                    ("room", RangeOperators.EQUAL),
                    (
                        Func(
                            F("check_in"),
                            F("check_out"),
                            Value("[)"),
                            function="daterange",
                            output_field=DateRangeField(),
                        ),
                        RangeOperators.OVERLAPS,
                    ),
                ],
                condition=~Q(status=BookingStatus.CANCELLED),
            ),
        ]

    def __str__(self):
        return self.reference


class BookingEvent(models.Model):
    """Audit trail. A null actor means the system."""

    booking = models.ForeignKey(
        Booking, on_delete=models.PROTECT, related_name="events", verbose_name=_("booking")
    )
    previous_status = models.CharField(
        max_length=12, choices=BookingStatus.choices, blank=True, verbose_name=_("previous status")
    )
    new_status = models.CharField(
        max_length=12, choices=BookingStatus.choices, verbose_name=_("new status")
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="booking_events",
        null=True,
        blank=True,
        verbose_name=_("done by"),
    )
    reason = models.CharField(max_length=200, blank=True, verbose_name=_("reason"))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("time"))

    class Meta:
        verbose_name = _("booking event")
        verbose_name_plural = _("booking events")
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.booking} → {self.get_new_status_display()}"
