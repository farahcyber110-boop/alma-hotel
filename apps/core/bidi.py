def ltr(value):
    """Keep dates, prices, phone numbers and references left-to-right inside Arabic text.

    Uses the Unicode isolate characters LRI (U+2066) and PDI (U+2069).
    """
    return f"\u2066{value}\u2069"
