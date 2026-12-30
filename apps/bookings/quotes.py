"""A quote is recalculated from the database every time. It is never stored and holds no room."""

from dataclasses import dataclass

from apps.bookings.pricing import Price, price_stay
from apps.core.dates import hotel_today
from apps.offers.models import Offer
from apps.offers.services import AUTO, OfferChoice, resolve_offer
from apps.rooms.availability import room_type_problem
from apps.rooms.models import RoomType
from apps.rooms.stay import Stay, validate_stay


@dataclass(frozen=True)
class Quote:
    room_type: RoomType
    stay: Stay
    choice: OfferChoice
    price: Price
    offer: Offer | None
    eligible_offers: tuple
    requested_offer: Offer | None
    offer_problems: tuple
    room_problem: str | None

    @property
    def is_bookable(self):
        """False until the guest resolves a room problem or an ineligible explicit offer."""
        return self.room_problem is None and not self.offer_problems


def build_quote(room_type, stay, choice=AUTO, *, today=None):
    """Price one room type for a stay. Raises ValidationError if the stay is no longer valid."""
    today = today or hotel_today()
    # A stay saved yesterday may be in the past today.
    stay = validate_stay(stay.check_in, stay.check_out, stay.guests, today=today)
    offers = resolve_offer(choice, room_type, stay, today=today)
    discount_pct = offers.applied.discount_pct if offers.applied else None
    return Quote(
        room_type=room_type,
        stay=stay,
        choice=choice,
        price=price_stay(room_type.nightly_price, stay.nights, discount_pct),
        offer=offers.applied,
        eligible_offers=offers.eligible,
        requested_offer=offers.requested,
        offer_problems=offers.problems,
        room_problem=room_type_problem(room_type, stay),
    )
