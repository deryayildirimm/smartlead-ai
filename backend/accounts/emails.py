from urllib.parse import urlencode

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string

from . import messages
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

    body = render_to_string(
        "accounts/emails/verify_email.txt",
        {
            "verification_url": verification_url,
            "valid_minutes": settings.PASSWORD_RESET_TIMEOUT // 60,
        },
    ).strip()

    return send_mail(
        subject=messages.EMAIL_VERIFICATION_SUBJECT,
        message=body,
        from_email=None,
        recipient_list=[user.email],
    )
