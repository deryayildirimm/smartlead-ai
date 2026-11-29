import logging
from smtplib import SMTPException
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth import views as auth_views
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views import View
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.generic.edit import FormView

from .forms import EmailForm, ReaderAuthenticationForm, ReaderPasswordResetForm, RegistrationForm
from .models import User
from .rate_limits import AuthRateLimitMixin
from .tokens import email_verification_token

EMAIL_MESSAGE = (
    "Uygun bir hesap varsa e-posta gönderdik. Gelen kutunu ve spam klasörünü kontrol et."
)


def send_verification(user):
    path = reverse(
        "verify-email",
        kwargs={
            "uidb64": urlsafe_base64_encode(force_bytes(user.pk)),
            "token": email_verification_token.make_token(user),
        },
    )
    body = render_to_string(
        "accounts/email_verification.txt",
        {"verification_url": settings.PUBLIC_BASE_URL + path},
    )
    try:
        send_mail("PassagePort e-posta doğrulama", body, settings.DEFAULT_FROM_EMAIL, [user.email])
    except (OSError, SMTPException):
        logging.getLogger(__name__).error("Verification email delivery failed.")


@method_decorator([csrf_protect, never_cache], name="dispatch")
class RegistrationView(AuthRateLimitMixin, FormView):
    rate_action = "registration"
    template_name = "accounts/form.html"
    form_class = RegistrationForm
    extra_context = {"kind": "register", "title": "Okumaya yer aç", "button": "Hesap oluştur"}

    def form_valid(self, form):
        user = None
        data = form.cleaned_data
        if not User.objects.filter(email__iexact=data["email"]).exists():
            try:
                with transaction.atomic():
                    user = User.objects.create_user(
                        email=data["email"],
                        password=data["password1"],
                        display_name=data["display_name"],
                    )
            except IntegrityError:
                pass  # Concurrent registration must not expose account existence.
        if user:
            send_verification(user)
        return render(
            request=self.request,
            template_name="accounts/message.html",
            context={
                "title": "E-postanı kontrol et",
                "message": EMAIL_MESSAGE,
            },
        )


class ReaderLoginView(AuthRateLimitMixin, auth_views.LoginView):
    template_name = "accounts/form.html"
    authentication_form = ReaderAuthenticationForm
    extra_context = {"kind": "login", "title": "Yeniden merhaba", "button": "Giriş yap"}


class AdminLoginView(ReaderLoginView):
    rate_action = "admin-login"
    authentication_form = AdminAuthenticationForm
    extra_context = {"kind": "login", "title": "Yönetici girişi", "button": "Giriş yap"}

    def get_default_redirect_url(self):
        return reverse("admin:index")


@method_decorator([csrf_protect, never_cache], name="dispatch")
class ResendVerificationView(AuthRateLimitMixin, FormView):
    rate_action = "verification"
    form_class = EmailForm
    template_name = "accounts/form.html"
    extra_context = {"kind": "resend", "title": "E-postanı doğrula", "button": "Bağlantı gönder"}

    def form_valid(self, form):
        user = User.objects.filter(
            email__iexact=form.cleaned_data["email"],
            is_active=True,
            email_verified_at=None,
        ).first()
        if user and user.has_usable_password():
            send_verification(user)
        return render(
            self.request,
            "accounts/message.html",
            {
                "title": "E-postanı kontrol et",
                "message": EMAIL_MESSAGE,
            },
        )


@method_decorator([csrf_protect, never_cache], name="dispatch")
class VerifyEmailView(View):
    def get_user(self, uidb64):
        try:
            return User.objects.get(pk=force_str(urlsafe_base64_decode(uidb64)), is_active=True)
        except (
            User.DoesNotExist,
            ValidationError,
            ValueError,
            TypeError,
            OverflowError,
            UnicodeDecodeError,
        ):
            return None

    def get(self, request, uidb64, token):
        user = self.get_user(uidb64)
        valid = bool(user and email_verification_token.check_token(user, token))
        return render(
            request, "accounts/verify.html", {"validlink": valid}, status=200 if valid else 400
        )

    def post(self, request, uidb64, token):
        user = self.get_user(uidb64)
        with transaction.atomic():
            if user:
                user = User.objects.select_for_update().get(pk=user.pk)
            if (
                not user
                or not user.is_active
                or not email_verification_token.check_token(user, token)
            ):
                return render(request, "accounts/verify.html", {"validlink": False}, status=400)
            user.email_verified_at = timezone.now()
            user.save(update_fields=["email_verified_at"])
        return redirect("login")


class ReaderPasswordResetView(AuthRateLimitMixin, auth_views.PasswordResetView):
    rate_action = "password-reset"
    form_class = ReaderPasswordResetForm
    template_name = "accounts/form.html"
    email_template_name = "accounts/password_reset_email.txt"
    subject_template_name = "accounts/password_reset_subject.txt"
    success_url = reverse_lazy("password-reset-done")
    extra_context = {
        "kind": "reset",
        "title": "Şifreni yenile",
        "button": "Yenileme bağlantısı gönder",
    }

    def form_valid(self, form):
        origin = urlsplit(settings.PUBLIC_BASE_URL)
        form.save(
            domain_override=origin.netloc,
            use_https=origin.scheme == "https",
            from_email=settings.DEFAULT_FROM_EMAIL,
            email_template_name=self.email_template_name,
            subject_template_name=self.subject_template_name,
            request=self.request,
        )
        return redirect(self.success_url)


class ReaderPasswordResetConfirmView(AuthRateLimitMixin, auth_views.PasswordResetConfirmView):
    rate_action = "password-confirm"
    template_name = "accounts/form.html"
    success_url = reverse_lazy("password-reset-complete")
    extra_context = {"kind": "confirm", "title": "Yeni şifren", "button": "Şifreyi kaydet"}


class ReaderPasswordChangeView(AuthRateLimitMixin, auth_views.PasswordChangeView):
    rate_action = "password-change"
    template_name = "accounts/form.html"
    success_url = reverse_lazy("reader-panel")
    extra_context = {"kind": "change", "title": "Şifreni değiştir", "button": "Şifreyi kaydet"}
