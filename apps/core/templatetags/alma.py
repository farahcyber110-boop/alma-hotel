from django import template
from django.utils.html import format_html
from django.utils.translation import get_language

from apps.core.money import format_jod

register = template.Library()


@register.filter
def tr(obj, field):
    """The `<field>_ar` or `<field>_en` value for the active language."""
    language = "ar" if (get_language() or "").startswith("ar") else "en"
    return getattr(obj, f"{field}_{language}")


@register.filter
def jod(value):
    return format_html('<bdi dir="ltr" class="whitespace-nowrap">{}</bdi>', format_jod(value))


@register.filter
def percent(value):
    """10.00 -> 10, 12.50 -> 12.5."""
    return f"{value.normalize():f}"


@register.inclusion_tag("components/photo.html")
def photo(image, alt, sizes, css="", eager=False):
    """An uploaded or seeded image, with the small variant when one exists."""
    srcset = ""
    if image and image.name.endswith("-lg.webp"):
        small = image.name.removesuffix("-lg.webp") + "-sm.webp"
        if image.storage.exists(small):
            srcset = f"{image.storage.url(small)} 640w, {image.url} 1280w"
    return {
        "src": image.url if image else "",
        "srcset": srcset,
        "alt": alt,
        "sizes": sizes,
        "css": css,
        "eager": eager,
    }
