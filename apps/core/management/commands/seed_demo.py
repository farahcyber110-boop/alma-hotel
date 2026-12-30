"""Create the fictional demo catalogue. Safe to re-run.

Existing rows are never changed; a demo photo is added only where there is none.
"""

from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.roles import ensure_staff_group
from apps.core import seed_data
from apps.core.models import HotelProfile
from apps.offers.models import Offer
from apps.rooms.models import Amenity, Room, RoomImage, RoomType

PHOTOS = Path(settings.BASE_DIR) / "static" / "images"


class Command(BaseCommand):
    help = "Seed the demo hotel profile, amenities, 3 room types, 19 rooms and 3 offers."

    @transaction.atomic
    def handle(self, *args, **options):
        created = {"hotel": 0, "amenities": 0, "room types": 0, "rooms": 0, "offers": 0}

        if not HotelProfile.objects.filter(pk=1).exists():
            HotelProfile.objects.create(pk=1, **seed_data.PROFILE, **self._contacts())
            created["hotel"] = 1

        amenities = {}
        for key, fields in seed_data.AMENITIES.items():
            fields = dict(fields)
            amenities[key], new = Amenity.objects.get_or_create(
                title_en=fields.pop("title_en"), defaults=fields
            )
            created["amenities"] += new

        types = {}
        for data in seed_data.ROOM_TYPES:
            data = dict(data)
            slug = data.pop("slug")
            numbers = data.pop("room_numbers")
            keys = data.pop("amenities")
            data["nightly_price"] = Decimal(data["nightly_price"])
            types[slug], new = RoomType.objects.get_or_create(slug=slug, defaults=data)
            created["room types"] += new
            if new:
                types[slug].amenities.set([amenities[k] for k in keys])
            for number in numbers:
                _, new_room = Room.objects.get_or_create(
                    room_number=str(number), defaults={"room_type": types[slug]}
                )
                created["rooms"] += new_room

        for data in seed_data.OFFERS:
            data = dict(data)
            slug = data.pop("slug")
            eligible = data.pop("room_types", [])
            data["discount_pct"] = Decimal(data["discount_pct"])
            offer, new = Offer.objects.get_or_create(slug=slug, defaults=data)
            created["offers"] += new
            if new and eligible:
                offer.eligible_room_types.set([types[s] for s in eligible])

        photos = self._add_photos(types, amenities)
        ensure_staff_group()

        summary = ", ".join(f"{name}: {count}" for name, count in created.items())
        self.stdout.write(self.style.SUCCESS(f"Created -> {summary}; photos added: {photos}"))

    def _add_photos(self, types, amenities):
        added = 0
        for slug, photos in seed_data.ROOM_PHOTOS.items():
            if types[slug].images.exists():
                continue
            for order, (name, alt_en, alt_ar) in enumerate(photos):
                image = RoomImage(
                    room_type=types[slug],
                    alt_en=alt_en,
                    alt_ar=alt_ar,
                    display_order=order,
                    is_cover=order == 0,
                )
                self._store(image, name)
                added += 1
        targets = [
            (Offer.objects.filter(slug=slug).first(), name)
            for slug, name in seed_data.OFFER_PHOTOS.items()
        ]
        targets += [(amenities[key], name) for key, name in seed_data.AMENITY_PHOTOS.items()]
        for row, name in targets:
            if row and not row.image:
                self._store(row, name)
                added += 1
        return added

    def _store(self, row, name):
        """Copy both sizes into media storage and point the row at the large one."""
        field = row.image.field
        for size in ("sm", "lg"):
            target = field.generate_filename(row, f"{name}-{size}.webp")
            if not field.storage.exists(target):
                with (PHOTOS / f"{name}-{size}.webp").open("rb") as source:
                    field.storage.save(target, File(source))
        row.image = field.generate_filename(row, f"{name}-lg.webp")
        row.save()

    def _contacts(self):
        import environ

        env = environ.Env()
        values = {
            "phone": env("HOTEL_PHONE", default=""),
            "email": env("HOTEL_EMAIL", default=""),
            "location_url": env("HOTEL_MAP_URL", default=""),
        }
        if not all(values.values()):
            raise CommandError("Set HOTEL_PHONE, HOTEL_EMAIL and HOTEL_MAP_URL in .env first.")
        return values
