from django.contrib.auth.views import LogoutView
from django.urls import path
from django.views.generic import TemplateView

from .auth_views import (
    ReaderLoginView,
    ReaderPasswordChangeView,
    ReaderPasswordResetConfirmView,
    ReaderPasswordResetView,
    RegistrationView,
    ResendVerificationView,
    VerifyEmailView,
)

urlpatterns = [
    path("uye-ol/", RegistrationView.as_view(), name="register"),
    path("giris/", ReaderLoginView.as_view(), name="login"),
    path("cikis/", LogoutView.as_view(), name="logout"),
    path("dogrulama-gonder/", ResendVerificationView.as_view(), name="resend-verification"),
    path("eposta-dogrula/<uidb64>/<token>/", VerifyEmailView.as_view(), name="verify-email"),
    path("sifremi-unuttum/", ReaderPasswordResetView.as_view(), name="password-reset"),
    path(
        "sifre-yenile/<uidb64>/<token>/",
        ReaderPasswordResetConfirmView.as_view(),
        name="password-reset-confirm",
    ),
    path("sifre-degistir/", ReaderPasswordChangeView.as_view(), name="password-change"),
    path(
        "sifre-baglantisi/",
        TemplateView.as_view(
            template_name="accounts/message.html",
            extra_context={
                "title": "E-postanı kontrol et",
                "message": "Uygun bir hesap varsa şifre yenileme bağlantısını gönderdik.",
            },
        ),
        name="password-reset-done",
    ),
    path(
        "sifre-yenilendi/",
        TemplateView.as_view(
            template_name="accounts/message.html",
            extra_context={
                "title": "Şifren yenilendi",
                "message": "Yeni şifrenle giriş yapabilirsin.",
            },
        ),
        name="password-reset-complete",
    ),
]
