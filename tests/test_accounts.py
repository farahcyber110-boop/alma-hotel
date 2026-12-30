"""Sign-up, sign-in, profile, password reset and the redirects and limits around them."""

import re
from datetime import datetime, timedelta

import pytest
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core import mail
from django.test import Client

from apps.accounts.models import User
from apps.bookings import draft
from apps.core.dates import hotel_today
from apps.rooms.stay import Stay

pytestmark = pytest.mark.django_db

PASSWORD = "x-Long-pass-123"  # the `user` fixture's password
STAY_URL = "/rooms/classic-room/stay/"


def signup(**overrides):
    data = {
        "full_name": "ليلى حداد",
        "email": "New.Guest@Example.test",
        "password1": "Quiet-River-58",
        "password2": "Quiet-River-58",
        "accept_terms": "on",
    }
    return data | overrides


def signed_in(client):
    return "_auth_user_id" in client.session


def page(response):
    assert response.status_code == 200
    return response.content.decode()


def save_stay(client):
    check_in = hotel_today() + timedelta(days=5)
    stay = Stay(check_in, check_in + timedelta(days=2), 2)
    session = client.session
    draft.set_stay(session, stay)
    session.save()
    client.cookies["sessionid"] = session.session_key
    return stay


# --- Sign up ---------------------------------------------------------------


def test_sign_up_creates_a_guest_signs_in_and_returns(client):
    response = client.post(
        "/register/", signup(next="/offers/", is_staff="on", is_superuser="on", groups="1")
    )
    assert response.status_code == 302 and response.url == "/offers/"
    created = User.objects.get()
    assert created.email == "new.guest@example.test" and created.full_name == "ليلى حداد"
    assert not created.is_staff and not created.is_superuser and not created.groups.exists()
    assert created.password != "Quiet-River-58" and created.check_password("Quiet-River-58")
    assert signed_in(client)


def test_duplicate_email_is_rejected_whatever_its_case(client, user):
    response = client.post("/register/", signup(email="GUEST@Example.TEST"))
    assert "An account with this email already exists." in page(response)
    assert User.objects.count() == 1 and not signed_in(client)


@pytest.mark.parametrize(
    "overrides, message",
    [
        ({"password1": "short1", "password2": "short1"}, "too short"),
        ({"password1": "password123", "password2": "password123"}, "too common"),
        ({"password1": "8413569270", "password2": "8413569270"}, "entirely numeric"),
        ({"password2": "Different-River-58"}, "do not match"),
        ({"accept_terms": ""}, "Please accept the terms"),
        ({"email": "not-an-email"}, "valid email"),
        ({"full_name": ""}, "required"),
    ],
)
def test_sign_up_validation(client, overrides, message):
    response = client.post("/register/", signup(**overrides))
    assert message in page(response)
    assert not User.objects.exists()


def test_passwords_are_never_echoed_back(client):
    html = page(client.post("/register/", signup(accept_terms="")))
    assert "Quiet-River-58" not in html and "New.Guest@Example.test" in html


# --- Sign in and out --------------------------------------------------------


def test_sign_in_ignores_email_case_and_rotates_the_session(client, user):
    stay = save_stay(client)
    before = client.session.session_key
    response = client.post(
        "/login/", {"username": "GUEST@example.test", "password": PASSWORD, "next": STAY_URL}
    )
    assert response.url == STAY_URL and signed_in(client)
    assert client.session.session_key != before
    assert draft.load(client.session).stay == stay


@pytest.mark.parametrize("email", ["guest@example.test", "nobody@example.test"])
def test_failed_sign_in_says_the_same_for_any_address(client, user, email):
    html = page(client.post("/login/", {"username": email, "password": "wrong-pass"}))
    assert "The email or password is incorrect." in html
    assert 'value="wrong-pass"' not in html and not signed_in(client)


def test_disabled_account_cannot_sign_in(client, user):
    User.objects.filter(pk=user.pk).update(is_active=False)
    html = page(client.post("/login/", {"username": user.email, "password": PASSWORD}))
    assert "The email or password is incorrect." in html and not signed_in(client)


@pytest.mark.parametrize(
    "target",
    [
        "https://evil.test/",
        "//evil.test/",
        "/\\evil.test/",
        "javascript:alert(1)",
        "/admin/",
        "/logout/",
        "/nope/",
    ],
)
def test_return_address_is_limited_to_known_local_pages(client, user, target):
    credentials = {"username": user.email, "password": PASSWORD}
    assert client.post("/login/", credentials | {"next": target}).url == "/"
    assert client.get("/login/", {"next": target}).url == "/"  # already signed in


def test_booking_context_survives_sign_up_and_language_switch(client, catalogue):
    stay = save_stay(client)
    html = page(client.get("/register/", {"next": STAY_URL}))
    assert "Classic Room" in html and "Price and availability are checked again" in html
    assert f'href="{STAY_URL}"' in html  # back to the stay

    client.post("/i18n/setlang/", {"language": "ar", "next": f"/register/?next={STAY_URL}"})
    assert "غرفة كلاسيك" in page(client.get("/register/", {"next": STAY_URL}))

    response = client.post("/register/", signup(next=STAY_URL))
    assert response.url == STAY_URL
    assert draft.load(client.session).stay == stay


def test_book_now_sends_a_guest_to_sign_in_and_back(client, catalogue):
    save_stay(client)
    html = page(client.get(STAY_URL))
    assert 'href="/checkout/"' in html and "Sign in to continue" in html
    assert client.get("/checkout/").url == "/login/?next=/checkout/"

    response = client.post("/register/", signup(next="/checkout/"))
    assert response.url == "/checkout/"
    html = page(client.get("/checkout/"))
    assert "Classic Room" in html and 'value="new.guest@example.test"' in html


def test_sign_out_is_post_only_and_clears_the_context(client, user):
    client.force_login(user)
    save_stay(client)
    assert client.get("/logout/").status_code == 405 and signed_in(client)
    assert client.post("/logout/").url == "/"
    assert not signed_in(client) and draft.load(client.session).stay is None


@pytest.mark.parametrize(
    "path", ["/login/", "/register/", "/logout/", "/password-reset/", "/account/edit/"]
)
def test_account_posts_need_csrf(user, path):
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(user)
    assert strict.post(path, {}).status_code == 403


# --- Attempt limits ---------------------------------------------------------


def test_sign_in_is_limited_after_five_failures(client, user):
    for _ in range(5):
        client.post("/login/", {"username": user.email, "password": "wrong"})
    # Even the right password waits, whatever case the address is typed in.
    for email in (user.email, "GUEST@EXAMPLE.TEST"):
        html = page(client.post("/login/", {"username": email, "password": PASSWORD}))
        assert "Too many attempts" in html and not signed_in(client)

    # Another address on the same connection, and this one from elsewhere, are not locked out.
    User.objects.create_user("other@example.test", PASSWORD, full_name="O")
    assert (
        client.post("/login/", {"username": "other@example.test", "password": PASSWORD}).status_code
        == 302
    )
    client.logout()
    response = client.post(
        "/login/", {"username": user.email, "password": PASSWORD}, REMOTE_ADDR="10.0.0.9"
    )
    assert response.status_code == 302


def test_one_connection_cannot_try_many_accounts(client, user):
    for n in range(30):
        client.post("/login/", {"username": f"a{n}@example.test", "password": "wrong"})
    html = page(client.post("/login/", {"username": user.email, "password": PASSWORD}))
    assert "Too many attempts" in html


def test_a_successful_sign_in_resets_the_count(client, user):
    for _ in range(2):
        for _ in range(4):
            client.post("/login/", {"username": user.email, "password": "wrong"})
        right = {"username": user.email, "password": PASSWORD}
        assert client.post("/login/", right).status_code == 302
        client.logout()


def test_admin_sign_in_is_limited_too(client):
    User.objects.create_superuser("boss@example.test", PASSWORD, full_name="B")
    for _ in range(5):
        client.post("/admin/login/", {"username": "boss@example.test", "password": "wrong"})
    html = page(
        client.post("/admin/login/", {"username": "boss@example.test", "password": PASSWORD})
    )
    assert "Too many attempts" in html and not signed_in(client)


# --- Profile and password ---------------------------------------------------


@pytest.mark.parametrize("path", ["/account/", "/account/edit/", "/account/password/"])
def test_private_pages_need_sign_in_and_are_not_cached(client, user, path):
    assert client.get(path).url == f"/login/?next={path}"
    client.force_login(user)
    assert "no-store" in client.get(path).headers["Cache-Control"]


def test_account_shows_only_your_own_details_and_no_admin_link(client, user):
    User.objects.create_user("secret@example.test", PASSWORD, full_name="Someone Else")
    client.force_login(user)
    html = page(client.get("/account/"))
    assert "guest@example.test" in html and "secret@example.test" not in html
    assert ">TG<" in html and "Phone not added" in html and 'href="/admin/"' not in html

    User.objects.filter(pk=user.pk).update(is_staff=True)
    assert 'href="/admin/"' in page(client.get("/account/"))


def profile(**overrides):
    return {"full_name": "Test Guest", "email": "guest@example.test", "phone": ""} | overrides


def test_name_and_phone_change_without_a_password(client, user):
    client.force_login(user)
    other = User.objects.create_user("o@example.test", PASSWORD, full_name="O")
    response = client.post(
        "/account/edit/",
        profile(full_name="New Name", phone="+962 7 9000 0000", id=other.pk, is_staff="on"),
    )
    assert response.url == "/account/"
    user.refresh_from_db()
    other.refresh_from_db()
    assert (user.full_name, user.phone, user.is_staff) == ("New Name", "+962790000000", False)
    assert other.full_name == "O"


@pytest.mark.parametrize("phone", ["abc", "123", "+" + "1" * 16, "<script>"])
def test_bad_phone_numbers_are_rejected(client, user, phone):
    client.force_login(user)
    assert "valid phone number" in page(client.post("/account/edit/", profile(phone=phone)))


def test_email_change_needs_the_current_password(client, user):
    client.force_login(user)
    for password in ("", "wrong"):
        response = client.post(
            "/account/edit/", profile(email="next@example.test", current_password=password)
        )
        assert "Enter your current password." in page(response)
    user.refresh_from_db()
    assert user.email == "guest@example.test"

    client.post("/account/edit/", profile(email="Next@Example.test", current_password=PASSWORD))
    user.refresh_from_db()
    assert user.email == "next@example.test" and signed_in(client)


def test_email_change_rejects_another_accounts_address(client, user):
    User.objects.create_user("taken@example.test", PASSWORD, full_name="T")
    client.force_login(user)
    response = client.post(
        "/account/edit/", profile(email="TAKEN@example.test", current_password=PASSWORD)
    )
    assert "already exists" in page(response)


def test_change_password_keeps_this_session_and_ends_others(client, user):
    client.force_login(user)
    elsewhere = Client()
    elsewhere.force_login(user)
    values = {"new_password1": "Silver-Cloud-77", "new_password2": "Silver-Cloud-77"}

    response = client.post("/account/password/", values | {"old_password": "wrong"})
    assert "incorrectly" in page(response)

    response = client.post("/account/password/", values | {"old_password": PASSWORD})
    assert response.url == "/account/"
    assert client.get("/account/").status_code == 200
    assert elsewhere.get("/account/").status_code == 302
    user.refresh_from_db()
    assert user.check_password("Silver-Cloud-77")


def test_guessing_the_current_password_is_limited(client, user):
    client.force_login(user)
    for _ in range(5):
        client.post("/account/password/", {"old_password": "wrong"})
    response = client.post("/account/password/", {"old_password": PASSWORD})
    assert "Too many attempts" in page(response)


# --- Password reset ---------------------------------------------------------


def request_reset(client, email):
    return client.post("/password-reset/", {"email": email})


def reset_link():
    return re.search(r"http://testserver(/reset/\S+/)", mail.outbox[-1].body).group(1)


def test_reset_answers_the_same_for_known_and_unknown_addresses(client, user):
    known = request_reset(client, "GUEST@example.test")
    unknown = request_reset(client, "nobody@example.test")
    assert known.url == unknown.url == "/password-reset/sent/"
    assert page(client.get(known.url)).count("If an account exists") == 1
    assert [m.to for m in mail.outbox] == [["guest@example.test"]]


def test_reset_link_works_once_and_sets_the_new_password(client, user):
    request_reset(client, user.email)
    link = reset_link()
    form_url = client.get(link).url
    values = {"new_password1": "Silver-Cloud-77", "new_password2": "Silver-Cloud-77"}
    assert client.post(form_url, values).url == "/reset/done/"
    user.refresh_from_db()
    assert user.check_password("Silver-Cloud-77") and not signed_in(client)

    assert "This link no longer works" in page(Client().get(link, follow=True))


def test_reset_link_expires_after_an_hour(client, user, monkeypatch):
    request_reset(client, user.email)
    later = datetime.now() + timedelta(minutes=61)
    monkeypatch.setattr(PasswordResetTokenGenerator, "_now", lambda self: later)
    assert "This link no longer works" in page(client.get(reset_link(), follow=True))


def test_reset_email_is_arabic_for_an_arabic_visitor(client, user):
    client.cookies["django_language"] = "ar"
    request_reset(client, user.email)
    assert mail.outbox[0].subject == "إعادة تعيين كلمة مرور ألمى"
    assert "اختر كلمة مرور جديدة" in mail.outbox[0].body


def test_reset_requests_are_limited(client, user):
    for _ in range(5):
        request_reset(client, user.email)
    assert "Too many attempts" in page(request_reset(client, user.email))
    assert len(mail.outbox) == 5


def test_reset_admits_when_email_cannot_be_sent(client, user, settings):
    settings.EMAIL_BACKEND = "apps.core.mail.UnconfiguredEmailBackend"
    for response in (client.get("/password-reset/"), request_reset(client, user.email)):
        html = page(response)
        assert "not available at the moment" in html and "Check Your Email" not in html


def test_console_email_is_declared(client, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
    assert "no real email is sent" in page(client.get("/password-reset/sent/"))
