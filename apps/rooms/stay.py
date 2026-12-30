"""Date-only stays over [check_in, check_out), validated against the date in Amman."""

import calendar
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from apps.core.dates import hotel_today

MIN_GUESTS = 1
MAX_GUESTS = 4
DEFAULT_GUESTS = 2
MAX_ADVANCE_MONTHS = 24
MAX_NIGHTS = 365


@dataclass(frozen=True)
class Stay:
    check_in: date
    check_out: date
    guests: int

    @property
    def nights(self):
        return (self.check_out - self.check_in).days


def add_months(day, months):
    """Same calendar day `months` later, or the last day of a shorter month."""
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    month += 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def latest_check_in(today):
    return add_months(today, MAX_ADVANCE_MONTHS)


def _is_date(value):
    # A datetime is a date subclass, but stays carry no time of day.
    return isinstance(value, date) and not isinstance(value, datetime)


def validate_stay(check_in, check_out, guests, *, today=None):
    """Return a Stay, or raise ValidationError with messages keyed by field name."""
    today = today or hotel_today()
    errors = {}

    if not _is_date(check_in):
        errors["check_in"] = _("Choose a check-in date.")
    elif check_in < today:
        errors["check_in"] = ValidationError(_("Check-in cannot be in the past."), code="past")
    elif check_in > latest_check_in(today):
        errors["check_in"] = _("Check-in can be at most 24 months ahead.")

    if not _is_date(check_out):
        errors["check_out"] = _("Choose a check-out date.")
    elif _is_date(check_in):
        if check_out <= check_in:
            errors["check_out"] = ValidationError(
                _("Check-out must be after check-in."), code="order"
            )
        elif check_out - check_in > timedelta(days=MAX_NIGHTS):
            errors["check_out"] = _("A stay can be at most 365 nights.")

    if type(guests) is not int or not MIN_GUESTS <= guests <= MAX_GUESTS:
        errors["guests"] = _("Choose between 1 and 4 guests.")

    if errors:
        raise ValidationError(errors)
    return Stay(check_in, check_out, guests)


def default_stay(today=None):
    """The editable proposal on Home: tonight, for two guests."""
    today = today or hotel_today()
    return Stay(today, today + timedelta(days=1), DEFAULT_GUESTS)
