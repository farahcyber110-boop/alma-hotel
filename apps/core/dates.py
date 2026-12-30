from zoneinfo import ZoneInfo

from django.utils import timezone

HOTEL_TZ = ZoneInfo("Asia/Amman")


def hotel_today():
    """Today's date at the hotel. All booking rules use this, never the server or browser date."""
    return timezone.localdate(timezone=HOTEL_TZ)
