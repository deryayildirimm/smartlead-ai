from uuid import UUID

from django.db import transaction
from django.utils import timezone

from .exceptions import InvalidEmailVerificationLink
from .models import User
from .tokens import email_verification_token


@transaction.atomic
def verify_email(*, user_id: UUID, token: str) -> None:
    user = (
        User.objects.select_for_update()
        .filter(pk=user_id)
        .first()
    )

    if (
        user is None
        or not user.is_active
        or user.email_verified_at is not None
        or not email_verification_token.check_token(user, token)
    ):
        raise InvalidEmailVerificationLink()

    user.email_verified_at = timezone.now()
    user.save(update_fields=["email_verified_at"])