from django.utils.crypto import salted_hmac
from rest_framework.throttling import BaseThrottle

from .rate_limits import consume_registration_attempt


class RegistrationThrottle(BaseThrottle):
    key_salt = "accounts.registration.ip"

    def allow_request(self, request, view):
        if request.method != "POST":
            return True

        client_ip = request.META.get("REMOTE_ADDR") or "unknown"

        key = salted_hmac(
            self.key_salt,
            client_ip,
            algorithm="sha256",
        ).hexdigest()

        allowed, self.retry_after = consume_registration_attempt(key)
        return allowed

    def wait(self):
        return self.retry_after


class EmailVerificationThrottle(RegistrationThrottle):
    key_salt = "accounts.email_verification.ip"