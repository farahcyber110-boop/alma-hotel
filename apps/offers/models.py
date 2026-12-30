from django.db import models
from django.db.models import F, Q
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class Offer(TimeStampedModel):
    """Conditions are conjunctive. Offers never depend on the payment method."""

    slug = models.SlugField(max_length=80, unique=True, verbose_name=_("web address name"))
    title_en = models.CharField(max_length=100, verbose_name=_("title (English)"))
    title_ar = models.CharField(max_length=100, verbose_name=_("title (Arabic)"))
    description_en = models.TextField(verbose_name=_("description (English)"))
    description_ar = models.TextField(verbose_name=_("description (Arabic)"))
    image = models.ImageField(upload_to="offers/", blank=True, verbose_name=_("photo"))
    discount_pct = models.DecimalField(
        max_digits=5, decimal_places=2, verbose_name=_("discount (%)")
    )
    minimum_nights = models.PositiveSmallIntegerField(
        null=True, blank=True, verbose_name=_("minimum nights")
    )
    advance_days = models.PositiveSmallIntegerField(
        null=True, blank=True, verbose_name=_("days booked in advance")
    )
    priority = models.PositiveSmallIntegerField(
        help_text=_("Breaks ties between equal discounts. The lower number wins."),
        verbose_name=_("priority"),
    )
    applies_to_all_rooms = models.BooleanField(
        default=False, verbose_name=_("applies to all rooms")
    )
    eligible_room_types = models.ManyToManyField(
        "rooms.RoomType", blank=True, related_name="offers", verbose_name=_("eligible room types")
    )
    # Validity is the booking date in Amman, inclusive. Blank means no limit.
    valid_from = models.DateField(null=True, blank=True, verbose_name=_("valid from"))
    valid_until = models.DateField(null=True, blank=True, verbose_name=_("valid until"))
    is_active = models.BooleanField(default=True, verbose_name=_("active"))

    class Meta:
        verbose_name = _("offer")
        verbose_name_plural = _("offers")
        ordering = ["priority", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(discount_pct__gt=0) & Q(discount_pct__lte=100),
                name="offer_discount_range",
                violation_error_message=_("The discount must be more than 0 and no more than 100."),
            ),
            models.CheckConstraint(
                condition=Q(valid_from__isnull=True)
                | Q(valid_until__isnull=True)
                | Q(valid_until__gte=F("valid_from")),
                name="offer_validity_order",
                violation_error_message=_("The last valid day cannot be before the first."),
            ),
        ]

    def __str__(self):
        return self.title_en
