from django import forms
from django.utils.translation import gettext_lazy as _

from apps.accounts.forms import Styled
from apps.accounts.phone import PhoneField


class CheckoutForm(Styled, forms.Form):
    guest_name = forms.CharField(
        label=_("Full name"),
        max_length=150,
        widget=forms.TextInput(attrs={"autocomplete": "name"}),
    )
    guest_email = forms.EmailField(
        label=_("Email"), widget=forms.EmailInput(attrs={"autocomplete": "email"})
    )
    guest_phone = PhoneField(
        label=_("Phone number"),
        max_length=32,
        help_text=_("Example: 07 9000 0000"),
    )
    special_requests = forms.CharField(
        label=_("Special requests (optional)"),
        required=False,
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 3, "maxlength": 500}),
        help_text=_("Up to 500 characters. Requests are not guaranteed."),
    )
    accept_terms = forms.BooleanField(
        label=_("I accept the Terms & Conditions, including the cancellation policy."),
        error_messages={"required": _("Please accept the terms to continue.")},
    )

    def __init__(self, data=None, *args, **kwargs):
        if data is not None and "special_requests" in data:
            # A browser sends a new line as two characters; count it once, as the field shows it.
            data = data.copy()
            data["special_requests"] = data["special_requests"].replace("\r\n", "\n")
        super().__init__(data, *args, **kwargs)
