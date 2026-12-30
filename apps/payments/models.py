from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel

MONEY = {"max_digits": 12, "decimal_places": 3}


class Payment(TimeStampedModel):
    class Method(models.TextChoices):
        PAY_AT_HOTEL = "pay_at_hotel", _("Pay at Hotel")
        ONLINE_SIMULATION = "online_simulation", _("Online Payment (Demo)")

    class Status(models.TextChoices):
        UNPAID = "unpaid", _("Unpaid")
        PAID = "paid", _("Paid")
        REFUNDED = "refunded", _("Refunded (demo)")

    class RefundKind(models.TextChoices):
        SIMULATED = "simulated", _("Simulated")
        MANUAL = "manual", _("Manual")

    booking = models.OneToOneField(
        "bookings.Booking",
        on_delete=models.PROTECT,
        related_name="payment",
        verbose_name=_("booking"),
    )
    method = models.CharField(
        max_length=20, choices=Method.choices, verbose_name=_("payment method")
    )
    amount = models.DecimalField(**MONEY, verbose_name=_("amount"))
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.UNPAID,
        verbose_name=_("payment status"),
    )
    transaction_ref = models.CharField(
        max_length=40, unique=True, null=True, blank=True, verbose_name=_("transaction reference")
    )
    paid_at = models.DateTimeField(null=True, blank=True, verbose_name=_("paid at"))
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recorded_payments",
        null=True,
        blank=True,
        verbose_name=_("recorded by"),
    )
    refunded_at = models.DateTimeField(null=True, blank=True, verbose_name=_("refunded at"))
    refunded_amount = models.DecimalField(
        null=True, blank=True, **MONEY, verbose_name=_("refunded amount")
    )
    refunded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recorded_refunds",
        null=True,
        blank=True,
        verbose_name=_("refunded by"),
    )
    refund_kind = models.CharField(
        max_length=10, choices=RefundKind.choices, blank=True, verbose_name=_("refund type")
    )
    refund_note = models.CharField(max_length=200, blank=True, verbose_name=_("refund note"))

    class Meta:
        verbose_name = _("payment")
        verbose_name_plural = _("payments")
        ordering = ["-created_at", "-id"]
        permissions = [
            ("record_payment", "Can record a payment at the hotel"),
            ("record_refund", "Can record a manual refund"),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(amount__gte=0), name="payment_amount_nonnegative"),
            models.CheckConstraint(
                condition=Q(status="unpaid") | Q(paid_at__isnull=False),
                name="payment_paid_requires_time",
            ),
            # NULL passes a SQL CHECK, so every refund field is tested for presence explicitly.
            models.CheckConstraint(
                condition=(
                    Q(
                        status="refunded",
                        refunded_at__isnull=False,
                        refunded_by__isnull=False,
                        refunded_amount__isnull=False,
                        refunded_amount=F("amount"),
                        refund_kind__in=["simulated", "manual"],
                    )
                    | (
                        ~Q(status="refunded")
                        & Q(
                            refunded_at__isnull=True,
                            refunded_by__isnull=True,
                            refunded_amount__isnull=True,
                            refund_kind="",
                        )
                    )
                ),
                name="payment_refund_complete",
            ),
        ]

    def __str__(self):
        return f"{self.booking} {self.get_status_display()}"


class PaymentAttempt(models.Model):
    """One online submission. A failed attempt exists without a booking or payment."""

    class Outcome(models.TextChoices):
        SUCCESS = "success", _("Success")
        FAILURE = "failure", _("Failure")

    attempt_id = models.CharField(max_length=64, unique=True)
    idempotency_key = models.CharField(max_length=64)
    attempt_number = models.PositiveSmallIntegerField(verbose_name=_("attempt number"))
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="payment_attempts",
        verbose_name=_("account"),
    )
    payment = models.ForeignKey(
        Payment,
        on_delete=models.PROTECT,
        related_name="attempts",
        null=True,
        blank=True,
        verbose_name=_("payment"),
    )
    outcome = models.CharField(max_length=8, choices=Outcome.choices, verbose_name=_("outcome"))
    reason_code = models.CharField(max_length=40, blank=True, verbose_name=_("reason code"))
    amount = models.DecimalField(**MONEY, verbose_name=_("amount"))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("time"))

    class Meta:
        verbose_name = _("payment attempt")
        verbose_name_plural = _("payment attempts")
        ordering = ["created_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["idempotency_key", "attempt_number"], name="attempt_key_number_unique"
            ),
            models.CheckConstraint(condition=Q(attempt_number__gte=1), name="attempt_number_min"),
            models.CheckConstraint(condition=Q(amount__gte=0), name="attempt_amount_nonnegative"),
        ]

    def __str__(self):
        return f"{self.attempt_number}: {self.get_outcome_display()}"
