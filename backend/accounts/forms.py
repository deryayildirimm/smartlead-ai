import logging
from smtplib import SMTPException

from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordResetForm,
    UserChangeForm,
    UserCreationForm,
)
from django.core.exceptions import ValidationError

from .models import User


class AdminUserCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("email", "display_name")


class AdminUserChangeForm(UserChangeForm):
    class Meta:
        model = User
        fields = "__all__"


class RegistrationForm(forms.Form):
    display_name = forms.CharField(max_length=150, label="Adın")
    email = forms.EmailField(max_length=254, label="E-posta")
    password1 = forms.CharField(strip=False, max_length=128, label="Şifre")
    password2 = forms.CharField(strip=False, max_length=128, label="Şifre tekrar")

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()

    def clean(self):
        data = super().clean()
        password = data.get("password1")
        if password and data.get("password2") and password != data["password2"]:
            self.add_error("password2", "Şifreler aynı olmalı.")
        if password:
            candidate = User(email=data.get("email", ""), display_name=data.get("display_name", ""))
            try:
                password_validation.validate_password(password, candidate)
            except ValidationError as error:
                self.add_error("password1", error)
        return data


class ReaderAuthenticationForm(AuthenticationForm):
    username = forms.EmailField(max_length=254, label="E-posta")
    password = forms.CharField(strip=False, max_length=128)
    error_messages = {
        "invalid_login": "E-posta veya şifre hatalı. E-posta doğrulamanı da kontrol et.",
        "inactive": "Bu hesapla giriş yapılamıyor.",
    }

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff and user.email_verified_at is None:
            raise ValidationError(self.error_messages["invalid_login"], code="invalid_login")


class EmailForm(forms.Form):
    email = forms.EmailField(max_length=254)

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()


class ReaderPasswordResetForm(PasswordResetForm):
    def send_mail(self, *args, **kwargs):
        try:
            super().send_mail(*args, **kwargs)
        except (OSError, SMTPException):
            logging.getLogger(__name__).error("Password reset email delivery failed.")
