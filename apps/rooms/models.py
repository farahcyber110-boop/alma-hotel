from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class Amenity(TimeStampedModel):
    class Icon(models.TextChoices):
        """Allow-list of bundled icons; admin cannot type an arbitrary name."""

        WIFI = "wifi", "Wi-Fi"
        AIR = "air-vent", _("Air conditioning")
        BATH = "bath", _("Private bathroom")
        CITY = "building-2", _("City view")
        SEATING = "armchair", _("Seating area")
        DINING = "utensils", _("Dining")
        SPA = "flower-2", _("Spa")
        EXPERIENCE = "mountain", _("Experience")
        LOUNGE = "coffee", _("Lounge")

    title_en = models.CharField(max_length=80, unique=True, verbose_name=_("title (English)"))
    title_ar = models.CharField(max_length=80, verbose_name=_("title (Arabic)"))
    description_en = models.TextField(blank=True, verbose_name=_("description (English)"))
    description_ar = models.TextField(blank=True, verbose_name=_("description (Arabic)"))
    icon = models.CharField(max_length=32, choices=Icon.choices, verbose_name=_("icon"))
    image = models.ImageField(upload_to="amenities/", blank=True, verbose_name=_("photo"))
    is_featured = models.BooleanField(default=False, verbose_name=_("featured on Home"))
    is_active = models.BooleanField(default=True, verbose_name=_("active"))

    class Meta:
        verbose_name = _("amenity")
        verbose_name_plural = _("amenities")
        ordering = ["id"]

    def __str__(self):
        return self.title_en


class RoomType(TimeStampedModel):
    slug = models.SlugField(max_length=80, unique=True, verbose_name=_("web address name"))
    name_en = models.CharField(max_length=80, verbose_name=_("name (English)"))
    name_ar = models.CharField(max_length=80, verbose_name=_("name (Arabic)"))
    description_en = models.TextField(verbose_name=_("description (English)"))
    description_ar = models.TextField(verbose_name=_("description (Arabic)"))
    bed_en = models.CharField(max_length=80, verbose_name=_("bed (English)"))
    bed_ar = models.CharField(max_length=80, verbose_name=_("bed (Arabic)"))
    view_en = models.CharField(max_length=80, verbose_name=_("view (English)"))
    view_ar = models.CharField(max_length=80, verbose_name=_("view (Arabic)"))
    nightly_price = models.DecimalField(
        max_digits=9,
        decimal_places=3,
        validators=[MinValueValidator(0)],
        verbose_name=_("nightly price (JOD)"),
    )
    max_guests = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)], verbose_name=_("maximum guests")
    )
    area_sqm = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)], verbose_name=_("area (m²)")
    )
    amenities = models.ManyToManyField(
        Amenity, blank=True, related_name="room_types", verbose_name=_("amenities")
    )
    is_active = models.BooleanField(default=True, verbose_name=_("active"))

    class Meta:
        verbose_name = _("room type")
        verbose_name_plural = _("room types")
        ordering = ["nightly_price", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(nightly_price__gte=0),
                name="roomtype_price_nonnegative",
                violation_error_message=_("The nightly price cannot be negative."),
            ),
            models.CheckConstraint(
                condition=Q(max_guests__gte=1),
                name="roomtype_max_guests_min",
                violation_error_message=_("A room type must allow at least one guest."),
            ),
            models.CheckConstraint(
                condition=Q(area_sqm__gte=1),
                name="roomtype_area_min",
                violation_error_message=_("The area must be at least 1 m²."),
            ),
        ]

    def __str__(self):
        return self.name_en


class Room(TimeStampedModel):
    room_number = models.CharField(max_length=10, unique=True, verbose_name=_("room number"))
    room_type = models.ForeignKey(
        RoomType, on_delete=models.PROTECT, related_name="rooms", verbose_name=_("room type")
    )
    is_active = models.BooleanField(default=True, verbose_name=_("active"))

    class Meta:
        verbose_name = _("room")
        verbose_name_plural = _("rooms")
        ordering = ["room_number"]
        indexes = [models.Index(fields=["room_type", "is_active"], name="room_type_active_idx")]

    def __str__(self):
        return self.room_number


class RoomImage(TimeStampedModel):
    room_type = models.ForeignKey(
        RoomType, on_delete=models.CASCADE, related_name="images", verbose_name=_("room type")
    )
    image = models.ImageField(upload_to="rooms/", verbose_name=_("photo"))
    alt_en = models.CharField(max_length=160, verbose_name=_("alternative text (English)"))
    alt_ar = models.CharField(max_length=160, verbose_name=_("alternative text (Arabic)"))
    display_order = models.PositiveSmallIntegerField(default=0, verbose_name=_("display order"))
    is_cover = models.BooleanField(default=False, verbose_name=_("cover photo"))

    class Meta:
        verbose_name = _("room image")
        verbose_name_plural = _("room images")
        ordering = ["display_order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["room_type"], condition=Q(is_cover=True), name="roomimage_one_cover"
            )
        ]

    def __str__(self):
        return f"{self.room_type} #{self.display_order}"


class RoomBlock(TimeStampedModel):
    """Maintenance over [start_date, end_date). Create only through a locking service."""

    room = models.ForeignKey(
        Room, on_delete=models.PROTECT, related_name="blocks", verbose_name=_("room")
    )
    start_date = models.DateField(verbose_name=_("start date"))
    end_date = models.DateField(verbose_name=_("end date"))
    reason = models.CharField(max_length=200, verbose_name=_("reason"))
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="room_blocks",
        verbose_name=_("created by"),
    )

    class Meta:
        verbose_name = _("maintenance block")
        verbose_name_plural = _("maintenance blocks")
        ordering = ["start_date", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(end_date__gt=F("start_date")), name="roomblock_end_after_start"
            )
        ]
        indexes = [
            models.Index(fields=["room", "start_date", "end_date"], name="roomblock_room_dates_idx")
        ]

    def __str__(self):
        return f"{self.room} {self.start_date} → {self.end_date}"
