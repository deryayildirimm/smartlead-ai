import os
from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403

if not ALLOWED_HOSTS:  # noqa: F405
    raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS is required in production.")
if SECRET_KEY.startswith("passageport-test-only"):  # noqa: F405
    raise ImproperlyConfigured("A test secret must not be used in production.")
origin = urlsplit(PUBLIC_BASE_URL)  # noqa: F405
if (
    origin.scheme != "https"
    or not origin.hostname
    or origin.hostname not in ALLOWED_HOSTS  # noqa: F405
    or origin.path
    or origin.query
    or origin.fragment
    or origin.username
    or origin.password
):
    raise ImproperlyConfigured("PUBLIC_BASE_URL must be an allowed HTTPS origin.")
if EMAIL_BACKEND != "django.core.mail.backends.smtp.EmailBackend" or not EMAIL_HOST:  # noqa: F405
    raise ImproperlyConfigured("Configure SMTP email delivery before enabling production accounts.")
if not EMAIL_USE_TLS or "@localhost" in DEFAULT_FROM_EMAIL:  # noqa: F405
    raise ImproperlyConfigured("Production email requires TLS and a real sender address.")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 3600
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
# Enable only behind a proxy that strips incoming X-Forwarded-Proto headers.
if os.environ.get("DJANGO_TRUST_PROXY", "false").lower() == "true":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
