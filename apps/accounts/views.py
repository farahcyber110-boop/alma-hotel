from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.urls import resolve, reverse, reverse_lazy
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters

from apps.accounts import throttle
from apps.accounts.forms import (
    ChangePasswordForm,
    LoginForm,
    NewPasswordForm,
    ProfileForm,
    RegisterForm,
    ResetRequestForm,
)
from apps.accounts.models import User
from apps.accounts.redirects import safe_next
from apps.bookings import draft
from apps.rooms.models import RoomType


def _auth_context(request):
    """Return address and, when the guest came from a stay, a short reminder of it."""
    target = safe_next(request)
    context = {"next": target, "back_url": target, "booking": None}
    match = resolve(target.split("?")[0])
    saved = draft.load(request.session)
    if match.url_name in ("select_stay", "checkout", "payment"):
        slug = match.kwargs.get("slug", saved.room_type)
        room = RoomType.objects.filter(slug=slug, is_active=True).first()
        if room and saved.stay:
            context["booking"] = {"room": room, "stay": saved.stay}
        if match.url_name != "select_stay":
            # Checkout needs a session, so Back returns to the stay instead of looping here.
            context["back_url"] = (
                reverse("select_stay", args=[room.slug]) if room else reverse("home")
            )
    elif match.url_name in (
        "account",
        "profile_edit",
        "password_change",
        "my_bookings",
        "booking_detail",
        "confirmation",
    ):
        # Those pages need a session, so Back goes Home instead of looping to this form.
        context["back_url"] = reverse("home")
    return context


@sensitive_post_parameters("password")
@never_cache
def login_view(request):
    if request.user.is_authenticated:
        return redirect(safe_next(request))
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        return redirect(safe_next(request))
    return render(request, "accounts/login.html", {"form": form, **_auth_context(request)})


@sensitive_post_parameters("password1", "password2")
@never_cache
def register_view(request):
    if request.user.is_authenticated:
        return redirect(safe_next(request))
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                user = form.save()
        except IntegrityError:
            # Two sign-ups for one address at once: the database constraint decides.
            form.add_error("email", _("An account with this email already exists."))
        else:
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            return redirect(safe_next(request))
    return render(request, "accounts/register.html", {"form": form, **_auth_context(request)})


@never_cache
@login_required
def account(request):
    words = request.user.full_name.split()
    initials = "".join(word[0] for word in words[:2]).upper() or request.user.email[0].upper()
    return render(request, "accounts/account.html", {"initials": initials})


@sensitive_post_parameters("current_password")
@never_cache
@login_required
def profile_edit(request):
    # A fresh copy, so a rejected form cannot alter the signed-in user shown on the page.
    person = User.objects.get(pk=request.user.pk)
    form = ProfileForm(request, request.POST or None, instance=person)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error("email", _("An account with this email already exists."))
        else:
            messages.success(request, _("Your profile has been saved."))
            return redirect("account")
    return render(request, "accounts/profile_edit.html", {"form": form})


@sensitive_post_parameters()
@never_cache
@login_required
def password_change(request):
    form = ChangePasswordForm(request, request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        update_session_auth_hash(request, form.user)
        messages.success(request, _("Your password has been changed."))
        return redirect("account")
    return render(request, "accounts/password_change.html", {"form": form})


def _email_available():
    return settings.EMAIL_BACKEND != "apps.core.mail.UnconfiguredEmailBackend"


def _console_email():
    return settings.EMAIL_BACKEND.endswith("console.EmailBackend")


class ResetRequest(auth_views.PasswordResetView):
    """Same answer for known and unknown addresses."""

    form_class = ResetRequestForm
    template_name = "registration/password_reset_form.html"
    email_template_name = "registration/password_reset_email.txt"
    subject_template_name = "registration/password_reset_subject.txt"
    success_url = reverse_lazy("password_reset_done")
    extra_context = {"back_url": reverse_lazy("login")}

    def get_context_data(self, **kwargs):
        return super().get_context_data(available=_email_available(), **kwargs)

    def form_valid(self, form):
        if not _email_available():
            return self.render_to_response(self.get_context_data(form=form))
        email = form.cleaned_data["email"]
        if throttle.blocked(self.request, "reset", email):
            form.add_error(None, throttle.MESSAGE)
            return self.form_invalid(form)
        throttle.record(self.request, "reset", email)
        return super().form_valid(form)


class ResetDone(auth_views.PasswordResetDoneView):
    template_name = "registration/password_reset_done.html"
    extra_context = {"back_url": reverse_lazy("login")}

    def get_context_data(self, **kwargs):
        return super().get_context_data(console=_console_email(), **kwargs)


class ResetConfirm(auth_views.PasswordResetConfirmView):
    form_class = NewPasswordForm
    template_name = "registration/password_reset_confirm.html"
    success_url = reverse_lazy("password_reset_complete")
    extra_context = {"back_url": reverse_lazy("login")}


class ResetComplete(auth_views.PasswordResetCompleteView):
    template_name = "registration/password_reset_complete.html"
    extra_context = {"back_url": reverse_lazy("login")}
