from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import AuthAttemptWindow


class Command(BaseCommand):
    help = "Remove expired authentication rate-limit windows (run daily)."

    def handle(self, *args, **options):
        count, _ = AuthAttemptWindow.objects.filter(
            started_at__lt=timezone.now() - timedelta(days=1)
        ).delete()
        self.stdout.write(f"Removed {count} expired authentication windows.")
