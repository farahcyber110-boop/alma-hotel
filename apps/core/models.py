from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("created at"))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_("updated at"))

    class Meta:
        abstract = True


class HotelProfile(TimeStampedModel):
    """The single hotel. The database allows only the row with id=1."""

    name_en = models.CharField(max_length=120, verbose_name=_("name (English)"))
    name_ar = models.CharField(max_length=120, verbose_name=_("name (Arabic)"))
    description_en = models.TextField(blank=True, verbose_name=_("description (English)"))
    description_ar = models.TextField(blank=True, verbose_name=_("description (Arabic)"))
    phone = models.CharField(max_length=32, verbose_name=_("phone number"))
    email = models.EmailField(verbose_name=_("email address"))
    address_en = models.CharField(max_length=200, verbose_name=_("address (English)"))
    address_ar = models.CharField(max_length=200, verbose_name=_("address (Arabic)"))
    location_url = models.URLField(max_length=500, verbose_name=_("location link"))
    terms_en = models.TextField(verbose_name=_("Terms & Conditions (English)"))
    terms_ar = models.TextField(verbose_name=_("Terms & Conditions (Arabic)"))
    terms_version = models.PositiveIntegerField(default=1, verbose_name=_("terms version"))
    privacy_en = models.TextField(verbose_name=_("Privacy Policy (English)"))
    privacy_ar = models.TextField(verbose_name=_("Privacy Policy (Arabic)"))

    class Meta:
        verbose_name = _("hotel settings")
        verbose_name_plural = _("hotel settings")
        constraints = [models.CheckConstraint(condition=Q(id=1), name="hotelprofile_singleton")]

    def __str__(self):
        return self.name_en
