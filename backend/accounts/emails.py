from urllib.parse import urlencode

from django.conf import settings
from django.core.mail import send_mail

from .tokens import email_verification_token


def send_verification_email(user):
    if not user.is_active or user.email_verified_at is not None:
        return 0

    token = email_verification_token.make_token(user)

    fragment = urlencode(
        {
            "user_id": str(user.pk),
            "token": token,
        }
    )

    verification_url = f"{settings.EMAIL_VERIFICATION_PAGE_URL}#{fragment}"
    valid_minutes = settings.PASSWORD_RESET_TIMEOUT // 60

    return send_mail(
        subject="PassagePort e-posta doğrulama",
        message=(
            "E-posta adresini doğrulamak için bağlantıyı aç:\n\n"
            f"{verification_url}\n\n"
            f"Bağlantı {valid_minutes} dakika geçerlidir.\n"
            "Açılan sayfada doğrulamayı onayla.\n"
            "Bu kaydı sen oluşturmadıysan mesajı dikkate alma."
        ),
        from_email=None,
        recipient_list=[user.email],
    )
