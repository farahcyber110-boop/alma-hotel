from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth.views import LogoutView
from django.urls import include, path
from django.utils.translation import gettext_lazy as _
from django.views.generic import RedirectView

from apps.accounts import views as account_views
from apps.accounts.forms import AdminLoginForm
from apps.bookings import checkout_views, my_stays
from apps.bookings import views as booking_views
from apps.core import views as core_views
from apps.offers import views as offer_views
from apps.rooms import views as room_views

admin.site.site_header = _("ALMA Hotel Amman")
admin.site.site_title = _("ALMA Admin")
admin.site.index_title = _("Overview")
admin.site.login_form = AdminLoginForm

urlpatterns = [
    path("", core_views.home, name="home"),
    path("rooms/", room_views.room_list, name="rooms"),
    # Addresses used before the room types were renamed.
    *[
        path(
            f"rooms/{old}/{page}",
            RedirectView.as_view(url=f"/rooms/{new}/{page}", permanent=True, query_string=True),
        )
        for old, new in (("deluxe-room", "classic-room"), ("executive-room", "premium-room"))
        for page in ("", "stay/")
    ],
    path("rooms/<slug:slug>/", room_views.room_detail, name="room_detail"),
    path("rooms/<slug:slug>/stay/", booking_views.select_stay, name="select_stay"),
    path("checkout/", checkout_views.checkout_view, name="checkout"),
    path("payment/", checkout_views.payment_view, name="payment"),
    path("confirmation/<slug:reference>/", checkout_views.confirmation_view, name="confirmation"),
    path(
        "confirmation/<slug:reference>/pdf/",
        checkout_views.confirmation_file,
        name="confirmation_pdf",
    ),
    path("my-bookings/", my_stays.my_bookings, name="my_bookings"),
    path("my-bookings/<slug:reference>/", my_stays.booking_detail, name="booking_detail"),
    path("offers/", offer_views.offer_list, name="offers"),
    path("offers/<slug:slug>/", offer_views.offer_detail, name="offer_detail"),
    path("help/", core_views.help_page, name="help"),
    path("terms/", core_views.policy, {"kind": "terms"}, name="terms"),
    path("privacy/", core_views.policy, {"kind": "privacy"}, name="privacy"),
    path("login/", account_views.login_view, name="login"),
    path("register/", account_views.register_view, name="register"),
    path("logout/", LogoutView.as_view(next_page="home"), name="logout"),
    path("account/", account_views.account, name="account"),
    path("account/edit/", account_views.profile_edit, name="profile_edit"),
    path("account/password/", account_views.password_change, name="password_change"),
    path("password-reset/", account_views.ResetRequest.as_view(), name="password_reset"),
    path("password-reset/sent/", account_views.ResetDone.as_view(), name="password_reset_done"),
    path(
        "reset/<uidb64>/<token>/",
        account_views.ResetConfirm.as_view(),
        name="password_reset_confirm",
    ),
    path("reset/done/", account_views.ResetComplete.as_view(), name="password_reset_complete"),
    path("i18n/", include("django.conf.urls.i18n")),
    # The theme's search address: its palette is not used, so it does not exist here.
    path("admin/search/", core_views.not_offered),
    path("admin/", admin.site.urls),
]

# Development only; production media needs persistent storage behind the web server.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
