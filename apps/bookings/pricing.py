"""The one price calculation, shared by quotes and (from stage 04) confirmation."""

from dataclasses import dataclass
from decimal import Decimal

from apps.core.money import quantize_jod


@dataclass(frozen=True)
class Price:
    nightly_rate: Decimal
    nights: int
    subtotal: Decimal
    discount: Decimal
    total: Decimal


def price_stay(nightly_rate, nights, discount_pct=None):
    """Discount is rounded to 0.001 JOD, half up; total is subtotal minus that discount."""
    if nights < 1:
        raise ValueError("A stay has at least one night.")
    subtotal = quantize_jod(nightly_rate * nights)
    discount = quantize_jod(subtotal * (discount_pct or 0) / Decimal(100))
    return Price(quantize_jod(nightly_rate), nights, subtotal, discount, subtotal - discount)
