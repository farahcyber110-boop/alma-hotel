"""Offer eligibility and selection. No offer depends on the payment method; offers never stack."""

from dataclasses import dataclass

from django.db.models import Q
from django.utils.formats import date_format
from django.utils.translation import get_language
from django.utils.translation import gettext as _

from apps.core.dates import hotel_today
from apps.offers.models import Offer

# Why an offer does not apply.
UNAVAILABLE = "unavailable"
NOT_YET_VALID = "not_yet_valid"
EXPIRED = "expired"
ROOM_TYPE = "room_type"
MINIMUM_NIGHTS = "minimum_nights"
ADVANCE_DAYS = "advance_days"


@dataclass(frozen=True)
class OfferChoice:
    """What the guest asked for: the best offer, one named offer, or the regular price."""

    AUTO = "auto"
    EXPLICIT = "explicit"
    NONE = "none"

    mode: str = AUTO
    slug: str | None = None

    def __post_init__(self):
        if self.mode not in (self.AUTO, self.EXPLICIT, self.NONE):
            raise ValueError("Unknown offer choice.")
        if (self.mode == self.EXPLICIT) != bool(self.slug):
            raise ValueError("Only an explicit choice names an offer.")

    @classmethod
    def explicit(cls, slug):
        return cls(cls.EXPLICIT, slug)


AUTO = OfferChoice()
NO_OFFER = OfferChoice(OfferChoice.NONE)


@dataclass(frozen=True)
class OfferResult:
    applied: Offer | None
    eligible: tuple  # best first
    requested: Offer | None  # the explicitly chosen offer, if it exists
    problems: tuple  # why the explicit choice does not apply


def current_offers(today=None):
    """Active offers that can be booked today, for listing."""
    today = today or hotel_today()
    return Offer.objects.filter(
        Q(valid_from__isnull=True) | Q(valid_from__lte=today),
        Q(valid_until__isnull=True) | Q(valid_until__gte=today),
        is_active=True,
    ).prefetch_related("eligible_room_types")


def room_types_for_offer(offer, room_types):
    """Narrow a RoomType queryset to the types the offer covers."""
    if offer.applies_to_all_rooms:
        return room_types
    return room_types.filter(offers=offer)


def covers_room_type(offer, room_type):
    if offer.applies_to_all_rooms:
        return True
    return any(t.pk == room_type.pk for t in offer.eligible_room_types.all())


def ineligibility(offer, room_type, stay, *, today=None):
    """Every condition the stay fails, or an empty tuple. All conditions must hold."""
    today = today or hotel_today()
    if not offer.is_active:
        return (UNAVAILABLE,)

    failed = []
    # Validity is about the day the booking is made, not the dates of the stay.
    if offer.valid_from and today < offer.valid_from:
        failed.append(NOT_YET_VALID)
    if offer.valid_until and today > offer.valid_until:
        failed.append(EXPIRED)
    if not covers_room_type(offer, room_type):
        failed.append(ROOM_TYPE)
    if offer.minimum_nights and stay.nights < offer.minimum_nights:
        failed.append(MINIMUM_NIGHTS)
    if offer.advance_days and (stay.check_in - today).days < offer.advance_days:
        failed.append(ADVANCE_DAYS)
    return tuple(failed)


def _preference(offer):
    # Largest discount, then the lower priority number, then the older row.
    return (-offer.discount_pct, offer.priority, offer.pk)


def resolve_offer(choice, room_type, stay, *, today=None):
    """Apply the guest's choice. An explicit choice is never swapped for another offer."""
    today = today or hotel_today()
    offers = list(Offer.objects.prefetch_related("eligible_room_types"))
    eligible = tuple(
        sorted(
            (o for o in offers if not ineligibility(o, room_type, stay, today=today)),
            key=_preference,
        )
    )

    if choice.mode == OfferChoice.NONE:
        return OfferResult(None, eligible, None, ())
    if choice.mode == OfferChoice.AUTO:
        return OfferResult(eligible[0] if eligible else None, eligible, None, ())

    requested = next((o for o in offers if o.slug == choice.slug), None)
    if requested is None:
        return OfferResult(None, eligible, None, (UNAVAILABLE,))
    problems = ineligibility(requested, room_type, stay, today=today)
    return OfferResult(None if problems else requested, eligible, requested, problems)


def problem_message(problem, offer=None):
    """Explain one failed condition in the active language."""
    if problem == MINIMUM_NIGHTS:
        return _("Minimum nights for this offer: %(count)s.") % {"count": offer.minimum_nights}
    if problem == ADVANCE_DAYS:
        return _("Days needed between booking and arrival: %(count)s.") % {
            "count": offer.advance_days
        }
    return {
        UNAVAILABLE: _("This offer is no longer available."),
        NOT_YET_VALID: _("This offer is not open for booking yet."),
        EXPIRED: _("This offer has ended."),
        ROOM_TYPE: _("This offer does not apply to this room type."),
    }[problem]


def conditions(offer):
    """The full terms of an offer as sentences in the active language."""
    language = "ar" if (get_language() or "").startswith("ar") else "en"
    lines = [
        _("Discount on the room rate: %(percent)s%%.")
        % {"percent": f"{offer.discount_pct.normalize():f}"}
    ]
    if offer.applies_to_all_rooms:
        lines.append(_("Applies to all room types."))
    else:
        names = [getattr(t, f"name_{language}") for t in offer.eligible_room_types.all()]
        lines.append(_("Applies only to: %(rooms)s.") % {"rooms": ", ".join(names)})
    if offer.minimum_nights:
        lines.append(problem_message(MINIMUM_NIGHTS, offer))
    if offer.advance_days:
        lines.append(problem_message(ADVANCE_DAYS, offer))
    if offer.valid_from:
        lines.append(_("Can be booked from %(date)s.") % {"date": date_format(offer.valid_from)})
    if offer.valid_until:
        lines.append(_("Can be booked until %(date)s.") % {"date": date_format(offer.valid_until)})
    lines.append(_("Valid with Pay at Hotel and Online Payment (Demo), at the same price."))
    lines.append(_("One offer per reservation; offers cannot be combined."))
    return lines
