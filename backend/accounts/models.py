import uuid

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone

from . import messages


class UserManager(BaseUserManager):
    use_in_migrations = True

    @classmethod
    def normalize_email(cls, email):
        return super().normalize_email(email).strip().lower()

    def create_user(self, email, password=None, **extra_fields):
        email = self.normalize_email(email)

        if not email:
            raise ValueError(messages.EMAIL_REQUIRED)

        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError(messages.SUPERUSER_STAFF_REQUIRED)

        if extra_fields.get("is_superuser") is not True:
            raise ValueError(messages.SUPERUSER_FLAG_REQUIRED)

        if not password:
            raise ValueError(messages.SUPERUSER_PASSWORD_REQUIRED)

        return self.create_user(email, password, **extra_fields)

    def get_by_natural_key(self, email):
        return self.get(email__iexact=self.normalize_email(email))


class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField("e-posta adresi", unique=True)
    display_name = models.CharField("görünen ad", max_length=150, blank=True)
    email_verified_at = models.DateTimeField("e-posta doğrulama zamanı", null=True, blank=True)
    is_active = models.BooleanField("hesap açık", default=True)
    is_staff = models.BooleanField("yönetim paneline erişim", default=False)
    date_joined = models.DateTimeField("kayıt zamanı", default=timezone.now)

    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "kullanıcı"
        verbose_name_plural = "kullanıcılar"
        constraints = [
            models.UniqueConstraint(Lower("email"), name="accounts_user_email_ci_unique")
        ]

    def clean(self):
        super().clean()
        self.email = UserManager.normalize_email(self.email)

    def save(self, *args, **kwargs):
        self.email = UserManager.normalize_email(self.email)
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.email


class ExternalIdentity(models.Model):
    class Provider(models.TextChoices):
        WIX = "wix", "Wix Members"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="external_identities")
    provider = models.CharField(max_length=20, choices=Provider, default=Provider.WIX)
    site_id = models.CharField(max_length=255)
    subject = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "dış kimlik"
        verbose_name_plural = "dış kimlikler"
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "site_id", "subject"], name="accounts_external_identity_unique"
            )
        ]

    def __str__(self):
        return f"{self.provider} / {self.user}"


class AuthRateLimit(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    attempts = models.PositiveIntegerField(default=0)
    window_started_at = models.DateTimeField(
        default=timezone.now,
        db_index=True,
    )
