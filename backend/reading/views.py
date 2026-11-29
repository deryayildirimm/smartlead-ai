from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Genre
from .serializers import ReadingSettingsInputSerializer
from .services import get_reading_settings, save_reading_settings


@login_required
@never_cache
@require_GET
@ensure_csrf_cookie
def reader_panel(request):
    if not request.user.is_staff and request.user.email_verified_at is None:
        return redirect("resend-verification")
    return render(request, "reading/reader.html")


class GenreListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(
            list(Genre.objects.filter(is_active=True).values("code", "name", "description"))
        )


class ReadingSettingsView(APIView):
    def get(self, request):
        return Response(get_reading_settings(request.user))

    def put(self, request):
        serializer = ReadingSettingsInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(save_reading_settings(request.user, serializer.validated_data))
