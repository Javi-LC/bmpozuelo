import io
from datetime import timedelta

from axes.models import AccessAttempt
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone


class OperationalCommandsTests(TestCase):
    def test_empty_legal_content_blocks_launch(self):
        call_command("bootstrap_club", stdout=io.StringIO())
        with self.assertRaises(CommandError):
            call_command("check_launch", stdout=io.StringIO())

    def test_retention_keeps_recent_attempts(self):
        recent = AccessAttempt.objects.create(
            username="recent", failures_since_start=1, attempt_time=timezone.now()
        )
        old = AccessAttempt.objects.create(
            username="old", failures_since_start=1, attempt_time=timezone.now()
        )
        AccessAttempt.objects.filter(pk=old.pk).update(
            attempt_time=timezone.now() - timedelta(days=31)
        )
        call_command("prune_operational_data", days=30, stdout=io.StringIO())
        self.assertTrue(AccessAttempt.objects.filter(pk=recent.pk).exists())
        self.assertFalse(AccessAttempt.objects.filter(pk=old.pk).exists())
        with self.assertRaises(CommandError):
            call_command("prune_operational_data", days=0)
