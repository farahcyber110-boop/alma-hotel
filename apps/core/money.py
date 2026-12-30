from decimal import ROUND_HALF_UP, Decimal

FILS = Decimal("0.001")


def quantize_jod(value):
    """The single JOD rounding rule, used both for quotes and at confirmation."""
    return Decimal(value).quantize(FILS, rounding=ROUND_HALF_UP)


def format_jod(value):
    """Three decimals and Western digits in both languages."""
    return f"{quantize_jod(value):f} JOD"
