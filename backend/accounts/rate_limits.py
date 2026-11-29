from datetime import timedelta

from django.db import transaction
from django.shortcuts import render
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import AuthAttemptWindow


def consume_limit(key, limit):
    now = timezone.now()
    digest = salted_hmac("passageport.auth.limit", key).hexdigest()
    with transaction.atomic():
        AuthAttemptWindow.objects.get_or_create(key=digest, defaults={"started_at": now})
        window = AuthAttemptWindow.objects.select_for_update().get(key=digest)
        if window.started_at <= now - timedelta(minutes=15):
            window.started_at, window.attempts = now, 0
        if window.attempts >= limit:
            return False
        window.attempts += 1
        window.save(update_fields=["attempts", "started_at"])
    return True


class AuthRateLimitMixin:
    """Database-backed limits work across workers; proxy headers are not trusted."""

    rate_action = "login"

    def dispatch(self, request, *args, **kwargs):
        if request.method == "POST":
            address = request.META.get("REMOTE_ADDR", "unknown")
            email = request.POST.get("email", request.POST.get("username", "")).strip().lower()
            allowed = consume_limit(f"{self.rate_action}:ip:{address}", 30)
            if allowed and email:
                allowed = consume_limit(f"{self.rate_action}:email:{email}", 10)
            if not allowed:
                response = render(
                    request,
                    "accounts/message.html",
                    {
                        "title": "Biraz ara verelim",
                        "message": "Çok fazla deneme yapıldı. 15 dakika sonra tekrar dene.",
                    },
                    status=429,
                )
                response["Retry-After"] = "900"
                response["Cache-Control"] = "no-store"
                return response
        return super().dispatch(request, *args, **kwargs)
