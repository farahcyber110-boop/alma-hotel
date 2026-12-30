"""International phone input: the chosen country in, E.164 out; saved numbers are kept."""

import pytest
from django.core.exceptions import ValidationError

from apps.accounts.forms import ProfileForm
from apps.accounts.phone import PhoneField, clean_phone
from apps.bookings.forms import CheckoutForm

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "value, country, stored",
    [
        ("079 000 0000", "JO", "+962790000000"),
        ("790000000", "JO", "+962790000000"),
        ("07400 123456", "GB", "+447400123456"),
        ("(202) 555-0143", "US", "+12025550143"),
        ("+44 7400 123456", "JO", "+447400123456"),
    ],
)
def test_numbers_are_stored_in_e164(value, country, stored):
    assert clean_phone(value, country) == stored


@pytest.mark.parametrize(
    "value, country",
    [
        ("123", "JO"),
        ("abc", "JO"),
        ("07400 123456", "JO"),  # British, not Jordanian
        ("+" + "1" * 16, "JO"),
        ("<script>", "JO"),
        ("079 000 0000 ext 12", "JO"),
    ],
)
def test_numbers_that_do_not_fit_the_country_are_refused(value, country):
    with pytest.raises(ValidationError) as refused:
        clean_phone(value, country)
    assert refused.value.code == "phone"


def checkout(**fields):
    data = {"guest_name": "A", "guest_email": "a@example.test", "accept_terms": "on"} | fields
    form = CheckoutForm(data)
    form.is_valid()
    return form


def test_checkout_uses_the_chosen_country_and_requires_a_number():
    form = checkout(guest_phone="07400 123456", guest_phone_country="GB")
    assert form.cleaned_data["guest_phone"] == "+447400123456"
    assert "guest_phone" in checkout(guest_phone="").errors


def test_jordan_is_the_default_also_for_a_made_up_country():
    for extra in ({}, {"guest_phone_country": "ZZ"}):
        form = checkout(guest_phone="079 000 0000", **extra)
        assert form.cleaned_data["guest_phone"] == "+962790000000"
    assert 'name="guest_phone_country" value="JO"' in str(CheckoutForm()["guest_phone"])


def profile(user, rf, phone, country="JO"):
    data = {"full_name": "A", "email": user.email, "phone": phone, "phone_country": country}
    request = rf.post("/account/edit/")
    request.user = user
    return ProfileForm(request, data, instance=user)


def test_profile_number_stays_optional(user, rf):
    form = profile(user, rf, "")
    assert form.is_valid() and form.cleaned_data["phone"] == ""


@pytest.mark.parametrize("sent", ["12 34", "1234"])
def test_an_unchanged_old_number_is_kept_as_it_was(user, rf, sent):
    # The list shows a saved number its own way, so the spaces may not come back.
    user.phone = "12 34"
    form = profile(user, rf, sent)
    assert form.is_valid() and form.cleaned_data["phone"] == ("12 34")


def test_a_changed_old_number_is_checked(user, rf):
    user.phone = "12 34"
    assert "phone" in profile(user, rf, "12 35").errors


def test_a_valid_old_number_becomes_e164_on_save(user, rf):
    user.phone = "+962 7 9000 0000"
    form = profile(user, rf, "7 9000 0000")
    assert form.is_valid() and form.save().phone == "+962790000000"


def test_the_field_is_required_only_where_it_was():
    assert CheckoutForm().fields["guest_phone"].required
    assert isinstance(CheckoutForm().fields["guest_phone"], PhoneField)


def test_only_pages_with_a_phone_field_load_the_list(client, user):
    client.force_login(user)
    assert "intlTelInput.min.js" in client.get("/account/edit/").content.decode()
    assert "intlTelInput" not in client.get("/account/").content.decode()
