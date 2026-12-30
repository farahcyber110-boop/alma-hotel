"""The guest's search and stay context, kept in the server-side session.

It holds choices only: dates, guests, room type and offer. Prices are never stored, and nothing
here reserves a room. Django keeps the session through login and drops it at logout.
"""

from dataclasses import dataclass, replace
from datetime import date

from django.core.exceptions import ValidationError

from apps.offers.services import AUTO, NO_OFFER, OfferChoice
from apps.rooms.stay import MAX_GUESTS, MIN_GUESTS, Stay, validate_stay

SESSION_KEY = "booking_draft"


@dataclass(frozen=True)
class Draft:
    check_in: date | None = None
    check_out: date | None = None
    guests: int | None = None
    room_type: str | None = None  # slug
    offer: OfferChoice = AUTO

    @property
    def stay(self):
        if self.check_in and self.check_out and self.guests:
            return Stay(self.check_in, self.check_out, self.guests)
        return None


def _parse_date(value):
    try:
        return date.fromisoformat(value)
    except TypeError, ValueError:
        return None


def _parse_offer(data):
    try:
        return OfferChoice(data.get("offer_mode", OfferChoice.AUTO), data.get("offer_slug"))
    except ValueError:
        return AUTO


def load(session, *, today=None):
    """Read the draft. Dates that are no longer valid are dropped; other choices survive."""
    data = session.get(SESSION_KEY)
    if not isinstance(data, dict):
        return Draft()

    guests = data.get("guests")
    if type(guests) is not int or not MIN_GUESTS <= guests <= MAX_GUESTS:
        guests = None

    check_in = _parse_date(data.get("check_in"))
    check_out = _parse_date(data.get("check_out"))
    try:
        validate_stay(check_in, check_out, guests or MIN_GUESTS, today=today)
    except ValidationError:
        check_in = check_out = None

    return Draft(check_in, check_out, guests, data.get("room_type"), _parse_offer(data))


def _save(session, draft):
    session[SESSION_KEY] = {
        "check_in": draft.check_in.isoformat() if draft.check_in else None,
        "check_out": draft.check_out.isoformat() if draft.check_out else None,
        "guests": draft.guests,
        "room_type": draft.room_type,
        "offer_mode": draft.offer.mode,
        "offer_slug": draft.offer.slug,
    }


def set_stay(session, stay):
    """Store a stay that has already passed validate_stay."""
    _save(
        session,
        replace(
            load(session), check_in=stay.check_in, check_out=stay.check_out, guests=stay.guests
        ),
    )


def select_room(session, room_type):
    _save(session, replace(load(session), room_type=room_type.slug))


def choose_offer(session, choice):
    _save(session, replace(load(session), offer=choice))


def browse_rooms(session):
    """A bare /rooms/ drops a chosen offer. Dates stay, and so does "continue without offer"."""
    draft = load(session)
    if draft.offer != NO_OFFER:
        _save(session, replace(draft, offer=AUTO))


def clear(session):
    session.pop(SESSION_KEY, None)
