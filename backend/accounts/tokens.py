from django.contrib.auth.tokens import PasswordResetTokenGenerator


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    key_salt = "accounts.email_verification"

    def _make_hash_value(self, user, timestamp):
        return (
            f"{user.pk}:{user.email}:{user.password}:"
            f"{user.email_verified_at}:{timestamp}"
        )


email_verification_token = EmailVerificationTokenGenerator()