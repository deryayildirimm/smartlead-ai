from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


from .throttles import RegistrationThrottle, EmailVerificationThrottle
from .serializers import RegisterSerializer, VerifyEmailSerializer
from django.db import transaction
from django.utils import timezone

from .models import User
from .tokens import email_verification_token


class MeView(APIView):
    def get(self, request):
        return Response(
            {
                "id": str(request.user.pk),
                "email": request.user.email,
                "display_name": request.user.display_name,
                "email_verified": request.user.email_verified_at is not None,
            }
        )

class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [RegistrationThrottle]
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        return Response(
            {
                "id": str(user.pk),
                "email": user.email,
                "display_name": user.display_name,
                "email_verified": user.email_verified_at is not None,
            },
            status=status.HTTP_201_CREATED,
        )

class VerifyEmailView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [EmailVerificationThrottle]

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            user = (
                User.objects.select_for_update()
                .filter(pk=serializer.validated_data["user_id"])
                .first()
            )

            if (
                user is None
                or not user.is_active
                or user.email_verified_at is not None
                or not email_verification_token.check_token(
                    user,
                    serializer.validated_data["token"],
                )
            ):
                return Response(
                    {
                        "detail": (
                            "Doğrulama bağlantısı geçersiz "
                            "veya süresi dolmuş."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            user.email_verified_at = timezone.now()
            user.save(update_fields=["email_verified_at"])

        return Response(
            {"detail": "E-posta adresin doğrulandı."},
            status=status.HTTP_200_OK,
        )