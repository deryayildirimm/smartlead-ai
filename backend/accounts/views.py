from django.db import transaction
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .exceptions import InvalidEmailVerificationLink
from .services import verify_email

from . import messages

from .serializers import (
    RegisterSerializer,
    UserResponseSerializer,
    VerifyEmailSerializer,
)
from .throttles import EmailVerificationThrottle, RegistrationThrottle



class MeView(APIView):
    def get(self, request):
        serializer = UserResponseSerializer(request.user)
        return Response(serializer.data )

class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [RegistrationThrottle]
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        return Response(
            UserResponseSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )

class VerifyEmailView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [EmailVerificationThrottle]

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            verify_email(
                user_id=serializer.validated_data["user_id"],
                token=serializer.validated_data["token"],
            )
        except InvalidEmailVerificationLink:
            return Response(
                {"detail": messages.INVALID_VERIFICATION_LINK},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {"detail": messages.EMAIL_VERIFICATION_SUCCEEDED},
            status=status.HTTP_200_OK,
        )