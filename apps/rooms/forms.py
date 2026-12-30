from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from apps.rooms.stay import validate_stay


class StayForm(forms.Form):
    """Dates and guests for the Home search and the stay picker. Rules live in validate_stay."""

    check_in = forms.DateField(label=_("Check-in"), input_formats=["%Y-%m-%d"])
    check_out = forms.DateField(label=_("Check-out"), input_formats=["%Y-%m-%d"])
    guests = forms.IntegerField(label=_("Guests"))

    def clean(self):
        data = super().clean()
        self.stay = None
        # A field that failed to parse already carries its own message.
        if self.errors:
            return data
        try:
            self.stay = validate_stay(data["check_in"], data["check_out"], data["guests"])
        except ValidationError as error:
            for field, messages in error.error_dict.items():
                self.add_error(field, messages)
        return data
