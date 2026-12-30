"""Owner-approved room type names and web addresses. IDs, rooms, prices and bookings stay."""

from django.db import migrations

# (old address, new address, old names, new names)
RENAMES = [
    ("deluxe-room", "classic-room", ("Deluxe Room", "غرفة ديلوكس"), ("Classic Room", "غرفة كلاسيك")),
    (
        "executive-room",
        "premium-room",
        ("Executive Room", "غرفة تنفيذية"),
        ("Premium Room", "غرفة بريميوم"),
    ),
]


def _rename(apps, renames):
    room_types = apps.get_model("rooms", "RoomType").objects
    for old_slug, new_slug, old, new in renames:
        room_types.filter(slug=old_slug).update(slug=new_slug)
        # A name the staff have changed themselves is left alone.
        room_types.filter(slug=new_slug, name_en=old[0]).update(name_en=new[0])
        room_types.filter(slug=new_slug, name_ar=old[1]).update(name_ar=new[1])


def forward(apps, schema_editor):
    _rename(apps, RENAMES)


def backward(apps, schema_editor):
    _rename(apps, [(new_slug, old_slug, new, old) for old_slug, new_slug, old, new in RENAMES])


class Migration(migrations.Migration):
    dependencies = [("rooms", "0004_experience_lounge_icon")]
    operations = [migrations.RunPython(forward, backward)]
