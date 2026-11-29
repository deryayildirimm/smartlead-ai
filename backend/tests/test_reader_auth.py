import re
from datetime import timedelta
from unittest.mock import patch

import pytest
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from accounts.models import AuthAttemptWindow, User
from accounts.tokens import email_verification_token

pytestmark = pytest.mark.django_db
PASSWORD = "an-example-strong-password-2026"


@pytest.fixture(autouse=True)
def mail_settings(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.PUBLIC_BASE_URL = "https://reader.example.com"


def registration(**overrides):
    return {
        "display_name": "Derya",
        "email": "derya@example.com",
        "password1": PASSWORD,
        "password2": PASSWORD,
        **overrides,
    }


def verification_path(user):
    return reverse(
        "verify-email",
        kwargs={
            "uidb64": urlsafe_base64_encode(force_bytes(user.pk)),
            "token": email_verification_token.make_token(user),
        },
    )


def verified_user(email="derya@example.com"):
    return User.objects.create_user(
        email,
        PASSWORD,
        display_name="Derya",
        email_verified_at=timezone.now(),
    )


def test_registration_creates_only_reader_and_requires_email_verification(client):
    response = client.post(
        reverse("register"),
        registration(
            email="DERYA@EXAMPLE.COM",
            is_staff="true",
            is_superuser="true",
            email_verified_at="now",
        ),
    )
    assert response.status_code == 200
    user = User.objects.get()
    assert user.email == "derya@example.com" and user.check_password(PASSWORD)
    assert user.password != PASSWORD
    assert not user.is_staff and not user.is_superuser and user.email_verified_at is None
    assert "_auth_user_id" not in client.session
    assert len(mail.outbox) == 1
    assert "https://reader.example.com/eposta-dogrula/" in mail.outbox[0].body
    assert (
        client.post(reverse("login"), {"username": user.email, "password": PASSWORD}).status_code
        == 200
    )
    assert "_auth_user_id" not in client.session


@pytest.mark.parametrize(
    "changes",
    [
        {"password1": "short", "password2": "short"},
        {"password2": "different"},
        {"email": "invalid"},
        {"display_name": ""},
    ],
)
def test_registration_rejects_invalid_data(client, changes):
    assert client.post(reverse("register"), registration(**changes)).context["form"].errors
    assert not User.objects.exists()


def test_duplicate_signup_does_not_replace_password_or_reveal_existence(client):
    first = client.post(reverse("register"), registration())
    original = User.objects.get().password
    duplicate = client.post(
        reverse("register"),
        registration(
            email="DERYA@example.com",
            password1="a-completely-new-password",
            password2="a-completely-new-password",
        ),
    )
    assert first.content == duplicate.content
    assert User.objects.count() == 1 and User.objects.get().password == original
    assert len(mail.outbox) == 1


def test_verification_is_explicit_single_use_and_does_not_log_user_in(client):
    user = User.objects.create_user("reader@example.com", PASSWORD)
    path = verification_path(user)
    assert client.get(path).status_code == 200
    user.refresh_from_db()
    assert user.email_verified_at is None  # Email scanners must not activate accounts.
    assert client.post(path).url == reverse("login")
    user.refresh_from_db()
    assert user.email_verified_at is not None and "_auth_user_id" not in client.session
    assert client.post(path).status_code == 400


def test_expired_verification_and_malformed_ids_are_rejected(client):
    user = User.objects.create_user("reader@example.com", PASSWORD)
    with patch.object(
        email_verification_token,
        "_now",
        return_value=(timezone.now() - timedelta(hours=2)).replace(tzinfo=None),
    ):
        path = verification_path(user)
    assert client.post(path).status_code == 400
    assert client.get("/eposta-dogrula/bm90LWEtdXVpZA/invalid/").status_code == 400
    user.refresh_from_db()
    assert user.email_verified_at is None


def test_login_session_panel_save_and_post_logout(client, settings_payload):
    user = verified_user()
    assert client.get(reverse("reader-panel")).status_code == 302
    response = client.post(reverse("login"), {"username": user.email.upper(), "password": PASSWORD})
    assert response.url == reverse("reader-panel")
    assert client.get(reverse("reader-panel")).status_code == 200
    assert client.get(reverse("me")).json()["id"] == str(user.pk)
    assert (
        client.put(
            reverse("reading-settings"), settings_payload, content_type="application/json"
        ).status_code
        == 200
    )
    assert client.get(reverse("reading-settings")).json()["configured"]
    assert client.get(reverse("logout")).status_code == 405
    assert client.post(reverse("logout")).url == reverse("login")
    assert client.get(reverse("me")).status_code == 403


def test_login_never_redirects_to_an_external_next_url(client):
    user = verified_user()
    response = client.post(
        reverse("login"),
        {"username": user.email, "password": PASSWORD, "next": "https://attacker.example/"},
    )
    assert response.url == reverse("reader-panel")


def test_reader_cannot_log_into_admin_even_with_valid_password(client):
    user = verified_user()
    client.post(reverse("staff-login"), {"username": user.email, "password": PASSWORD})
    assert "_auth_user_id" not in client.session
    client.post(reverse("login"), {"username": user.email, "password": PASSWORD})
    assert client.get("/admin/").status_code == 302


def test_staff_can_log_into_separate_admin_page(client):
    user = User.objects.create_superuser("admin@example.com", PASSWORD)
    response = client.post(reverse("staff-login"), {"username": user.email, "password": PASSWORD})
    assert response.url == "/admin/"
    assert client.get("/admin/").status_code == 200


@pytest.mark.parametrize(
    "name,data",
    [
        ("register", registration()),
        ("login", {"username": "derya@example.com", "password": PASSWORD}),
        ("password-reset", {"email": "derya@example.com"}),
        ("resend-verification", {"email": "derya@example.com"}),
    ],
)
def test_public_auth_posts_require_csrf(name, data):
    secure_client = Client(enforce_csrf_checks=True)
    assert secure_client.post(reverse(name), data).status_code == 403
    response = secure_client.get(reverse(name))
    assert response.status_code == 200
    data = {**data, "csrfmiddlewaretoken": secure_client.cookies["csrftoken"].value}
    assert secure_client.post(reverse(name), data).status_code in (200, 302)


def test_rate_limit_persists_across_clients_and_ignores_forged_proxy_headers(client):
    payload = {"username": "missing@example.com", "password": PASSWORD}
    for _ in range(10):
        assert client.post(reverse("login"), payload).status_code == 200
    response = Client().post(reverse("login"), payload, HTTP_X_FORWARDED_FOR="another-address")
    assert response.status_code == 429 and response["Retry-After"] == "900"
    AuthAttemptWindow.objects.update(started_at=timezone.now() - timedelta(minutes=16))
    assert client.post(reverse("login"), payload).status_code == 200


def test_resend_is_generic_and_never_links_passwordless_accounts(client):
    user = User.objects.create_user("external@example.com")
    first = client.post(reverse("resend-verification"), {"email": user.email})
    second = client.post(reverse("resend-verification"), {"email": "unknown@example.com"})
    assert first.content == second.content
    assert len(mail.outbox) == 0


def test_password_reset_is_single_use_and_invalidates_existing_sessions(client):
    user = verified_user()
    other = Client()
    other.force_login(user)
    response = client.post(reverse("password-reset"), {"email": user.email})
    assert response.url == reverse("password-reset-done") and len(mail.outbox) == 1
    link = re.search(r"https://reader.example.com(/sifre-yenile/\S+)", mail.outbox[0].body).group(1)
    response = client.get(link)
    assert response.status_code == 302  # Django removes token from browser URL.
    form_path = response.url
    new_password = "my-new-strong-password-2026"
    response = client.post(
        form_path, {"new_password1": new_password, "new_password2": new_password}
    )
    assert response.url == reverse("password-reset-complete")
    user.refresh_from_db()
    assert user.check_password(new_password) and "_auth_user_id" not in client.session
    assert other.get(reverse("me")).status_code == 403
    assert not default_token_generator.check_token(user, link.rstrip("/").split("/")[-1])


def test_password_change_keeps_current_session_but_revokes_others(client):
    user = verified_user()
    client.force_login(user)
    other = Client()
    other.force_login(user)
    response = client.post(
        reverse("password-change"),
        {
            "old_password": PASSWORD,
            "new_password1": "a-different-strong-password",
            "new_password2": "a-different-strong-password",
        },
    )
    assert response.url == reverse("reader-panel")
    assert client.get(reverse("me")).status_code == 200
    assert other.get(reverse("me")).status_code == 403


def test_disabled_account_cannot_login_or_be_verified(client):
    user = verified_user()
    path = verification_path(user)
    user.is_active = False
    user.save()
    client.post(reverse("login"), {"username": user.email, "password": PASSWORD})
    assert "_auth_user_id" not in client.session
    assert client.post(path).status_code == 400
