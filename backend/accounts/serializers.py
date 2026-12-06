from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction

from rest_framework import serializers

from .models import User


class RegisterSerializer(serializers.Serializer):
    display_name = serializers.CharField(max_length=150)
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        max_length=128,
    )
    password_confirm = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        max_length=128,
    )

    def validate_email(self, value):
        email = value.strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                "Bu e-posta adresi zaten kullanılıyor."
            )

        return email

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({
                "password_confirm": "Şifreler eşleşmiyor."
            })

        user = User(
            email=attrs["email"],
            display_name=attrs["display_name"],
        )

        try:
            validate_password(attrs["password"], user=user)
        except DjangoValidationError as error:
            raise serializers.ValidationError({
                "password": error.messages
            }) from error

        return attrs

    def create(self, validated_data):
        try:
            with transaction.atomic():
                return User.objects.create_user(
                    email=validated_data["email"],
                    password=validated_data["password"],
                    display_name=validated_data["display_name"],
                )
        except IntegrityError as error:
            email = validated_data["email"]

            if User.objects.filter(email__iexact=email).exists():
                raise serializers.ValidationError({
                    "email": ["Bu e-posta adresi zaten kullanılıyor."]
                }) from error

            raise


class VerifyEmailSerializer(serializers.Serializer):
    user_id = serializers.UUIDField(write_only=True)
    token = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        max_length=128,
    )