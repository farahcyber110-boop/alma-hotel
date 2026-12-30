from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
)
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from unfold.forms import AuthenticationForm as UnfoldAuthenticationForm

from apps.accounts import throttle
from apps.accounts.models import User
from apps.accounts.phone import PhoneField

PASSWORD_HINT = _("At least 8 characters, not only numbers, and not a common password.")


class Styled:
    """The shared input look, and left-to-right for values that never read right-to-left."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                continue
            widget.attrs["class"] = "field"
            if (
                isinstance(widget, (forms.EmailInput, forms.PasswordInput))
                or (widget.input_type if hasattr(widget, "input_type") else "") == "tel"
            ):
                widget.attrs["dir"] = "ltr"


class ThrottledLogin:
    """Count failed sign-ins and stop checking passwords once there are too many."""

    def clean(self):
        account = self.data.get("username", "")
        if throttle.blocked(self.request, "login", account):
            raise ValidationError(throttle.MESSAGE, code="throttled")
        try:
            data = super().clean()
        except ValidationError:
            throttle.record(self.request, "login", account)
            raise
        throttle.clear(self.request, "login", account)
        return data


class LoginForm(Styled, ThrottledLogin, AuthenticationForm):
    username = forms.EmailField(
        label=_("Email"), widget=forms.EmailInput(attrs={"autocomplete": "email"})
    )
    # One message for a wrong password, an unknown address and a disabled account.
    error_messages = {
        "invalid_login": _("The email or password is incorrect."),
        "inactive": _("The email or password is incorrect."),
    }


class AdminLoginForm(ThrottledLogin, UnfoldAuthenticationForm):
    pass


def _unused_email(email, exclude_pk=None):
    email = User.objects.normalize_email(email)
    if User.objects.filter(email__iexact=email).exclude(pk=exclude_pk).exists():
        raise ValidationError(_("An account with this email already exists."))
    return email


class RegisterForm(Styled, forms.Form):
    full_name = forms.CharField(
        label=_("Full name"),
        max_length=150,
        widget=forms.TextInput(attrs={"autocomplete": "name"}),
    )
    email = forms.EmailField(
        label=_("Email"), widget=forms.EmailInput(attrs={"autocomplete": "email"})
    )
    password1 = forms.CharField(
        label=_("Password"),
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text=PASSWORD_HINT,
    )
    password2 = forms.CharField(
        label=_("Confirm password"),
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    accept_terms = forms.BooleanField(
        label=_("I accept the Terms & Conditions and the Privacy Policy."),
        error_messages={"required": _("Please accept the terms to create an account.")},
    )

    def clean_email(self):
        return _unused_email(self.cleaned_data["email"])

    def clean(self):
        data = super().clean()
        first, second = data.get("password1"), data.get("password2")
        if first and second and first != second:
            self.add_error(
                "password2",
                ValidationError(_("The two passwords do not match."), code="password_mismatch"),
            )
        if first:
            candidate = User(email=data.get("email", ""), full_name=data.get("full_name", ""))
            try:
                password_validation.validate_password(first, candidate)
            except ValidationError as error:
                self.add_error("password1", error)
        return data

    def save(self):
        """Public sign-up only ever creates a guest: no role is read from the request."""
        return User.objects.create_user(
            self.cleaned_data["email"],
            self.cleaned_data["password1"],
            full_name=self.cleaned_data["full_name"],
        )


class ProfileForm(Styled, forms.ModelForm):
    current_password = forms.CharField(
        label=_("Current password"),
        required=False,
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
        help_text=_("Needed only if you change your email."),
    )

    phone = PhoneField(
        label=_("Phone number"),
        required=False,
        max_length=32,
        help_text=_("Optional. Example: 07 9000 0000"),
    )

    class Meta:
        model = User
        fields = ("full_name", "email", "phone")
        widgets = {
            "full_name": forms.TextInput(attrs={"autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
        }

    def __init__(self, request, *args, **kwargs):
        self.request = request
        super().__init__(*args, **kwargs)
        self.original_email = self.instance.email
        self.fields["phone"].stored = self.instance.phone

    def clean_email(self):
        return _unused_email(self.cleaned_data["email"], self.instance.pk)

    def clean(self):
        data = super().clean()
        email = data.get("email")
        if email and email != self.original_email:
            user, account = self.request.user, str(self.request.user.pk)
            if throttle.blocked(self.request, "password", account):
                self.add_error("current_password", throttle.MESSAGE)
            elif not user.check_password(data.get("current_password") or ""):
                throttle.record(self.request, "password", account)
                self.add_error("current_password", _("Enter your current password."))
        return data


class NewPasswordWording:
    """The same labels and short hint as on Sign Up, instead of Django's long list."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["new_password1"].help_text = PASSWORD_HINT
        self.fields["new_password2"].help_text = ""
        self.fields["new_password2"].label = _("Confirm password")
        if "old_password" in self.fields:
            self.fields["old_password"].label = _("Current password")


class ChangePasswordForm(NewPasswordWording, Styled, PasswordChangeForm):
    def __init__(self, request, *args, **kwargs):
        self.request = request
        super().__init__(request.user, *args, **kwargs)

    def clean_old_password(self):
        account = str(self.user.pk)
        if throttle.blocked(self.request, "password", account):
            raise ValidationError(throttle.MESSAGE)
        try:
            return super().clean_old_password()
        except ValidationError:
            throttle.record(self.request, "password", account)
            raise


class ResetRequestForm(Styled, PasswordResetForm):
    pass


class NewPasswordForm(NewPasswordWording, Styled, SetPasswordForm):
    pass
