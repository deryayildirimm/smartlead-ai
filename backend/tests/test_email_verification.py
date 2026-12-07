import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from accounts.tokens import email_verification_token

pytestmark = pytest.mark.django_db

VERIFY_EMAIL_URL = reverse("verify-email")


@pytest.fixture
def anonymous_api():
    return APIClient()


@pytest.fixture
def verification_data(reader):
    return {
        "user_id": str(reader.pk),
        "token": email_verification_token.make_token(reader),
    }


def test_valid_token_verifies_email(
    anonymous_api, reader, verification_data
):
    response = anonymous_api.post(
        VERIFY_EMAIL_URL, verification_data, format="json"
    )

    assert response.status_code == status.HTTP_200_OK

    reader.refresh_from_db()
    assert reader.email_verified_at is not None


def test_tampered_token_does_not_verify_email(
    anonymous_api, reader, verification_data
):
    verification_data["token"] += "x"

    response = anonymous_api.post(
        VERIFY_EMAIL_URL, verification_data, format="json"
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST

    reader.refresh_from_db()
    assert reader.email_verified_at is None


def test_verification_link_cannot_be_reused(
    anonymous_api, reader, verification_data
):
    first = anonymous_api.post(
        VERIFY_EMAIL_URL, verification_data, format="json"
    )
    assert first.status_code == status.HTTP_200_OK

    reader.refresh_from_db()
    verified_at = reader.email_verified_at

    second = anonymous_api.post(
        VERIFY_EMAIL_URL, verification_data, format="json"
    )
    assert second.status_code == status.HTTP_400_BAD_REQUEST

    reader.refresh_from_db()
    assert reader.email_verified_at == verified_at


def test_inactive_account_cannot_be_verified(
    anonymous_api, reader, verification_data
):
    reader.is_active = False
    reader.save(update_fields=["is_active"])

    response = anonymous_api.post(
        VERIFY_EMAIL_URL, verification_data, format="json"
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST

    reader.refresh_from_db()
    assert reader.email_verified_at is None