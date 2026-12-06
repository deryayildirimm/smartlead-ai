from datetime import timedelta
from math import ceil

from django.db import transaction
from django.utils import timezone

from .models import AuthRateLimit


REGISTRATION_LIMIT = 10
REGISTRATION_WINDOW = timedelta(minutes=15)


def consume_registration_attempt(key):
    with transaction.atomic():
        counter, _ = (
            AuthRateLimit.objects
            .select_for_update()
            .get_or_create(key=key)
        )

        now = timezone.now()
        expires_at = counter.window_started_at + REGISTRATION_WINDOW

        if now >= expires_at:
            counter.attempts = 0
            counter.window_started_at = now
            expires_at = now + REGISTRATION_WINDOW

        if counter.attempts >= REGISTRATION_LIMIT:
            remaining_seconds = ceil((expires_at - now).total_seconds())
            return False, remaining_seconds

        counter.attempts += 1
        counter.save(update_fields=["attempts", "window_started_at"])

    return True, 0