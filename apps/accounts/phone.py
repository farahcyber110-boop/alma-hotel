"""International phone numbers: a number plus the chosen country in, E.164 out."""

import phonenumbers
from django import forms
from django.core.exceptions import ValidationError
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

DEFAULT_COUNTRY = "JO"


def _parse(value, country):
    try:
        return phonenumbers.parse(value, country)
    except phonenumbers.NumberParseException:
        return None


def _e164(number):
    return phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.E164)


def clean_phone(value, country=DEFAULT_COUNTRY):
    """The number in E.164 form. One that starts with + names its own country."""
    number = _parse(value.strip(), country)
    if number is None or number.extension or not phonenumbers.is_valid_number(number):
        raise ValidationError(_("Enter a valid phone number."), code="phone")
    return _e164(number)


class PhoneInput(forms.TextInput):
    """A telephone input with the chosen country beside it; static/js/phone.js adds the list.

    Without scripts it is a plain input: Jordanian numbers as dialled, others with a + code.
    """

    input_type = "tel"
    country = DEFAULT_COUNTRY

    def __init__(self, attrs=None):
        super().__init__({"autocomplete": "tel", "data-phone": True} | (attrs or {}))

    def value_from_datadict(self, data, files, name):
        # A widget belongs to one form instance, so it may remember what came with the number.
        code = str(data.get(f"{name}_country", "")).upper()
        self.country = code if code in phonenumbers.SUPPORTED_REGIONS else DEFAULT_COUNTRY
        return super().value_from_datadict(data, files, name)

    def render(self, name, value, attrs=None, renderer=None):
        return super().render(name, value, attrs, renderer) + format_html(
            '<input type="hidden" name="{}_country" value="{}" data-phone-country>',
            name,
            self.country,
        )


class PhoneField(forms.CharField):
    widget = PhoneInput
    # A number saved before these rules: left exactly as it is while the guest does not change it.
    stored = ""

    def clean(self, value):
        value = super().clean(value)
        if not value:
            return value
        try:
            return clean_phone(value, self.widget.country)
        except ValidationError:
            if self.stored and self._same_as_stored(value):
                return self.stored
            raise

    def _same_as_stored(self, value):
        old, new = _parse(self.stored, DEFAULT_COUNTRY), _parse(value, self.widget.country)
        if old is None or new is None:
            return value == self.stored
        return _e164(old) == _e164(new)
