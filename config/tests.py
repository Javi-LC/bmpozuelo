import os
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase


class ProductionConfigurationTests(SimpleTestCase):
    def test_production_fails_closed_and_passes_deployment_checks(self):
        base_env = dict(os.environ)
        base_env.update(
            {
                "DJANGO_SETTINGS_MODULE": "config.settings.production",
                "SECRET_KEY": "test-value-only-" + "x" * 64,
                "ALLOWED_HOSTS": "club.example.test",
                "SITE_URL": "https://club.example.test",
                "DATABASE_URL": "postgres://ci:ci@localhost:5432/ci",
                "EMAIL_HOST": "smtp.example.test",
                "DEFAULT_FROM_EMAIL": "no-reply@example.test",
            }
        )
        root = Path(__file__).resolve().parent.parent
        for key, value in (
            ("SECRET_KEY", "weak"),
            ("ALLOWED_HOSTS", "*"),
            ("SITE_URL", "http://club.example.test"),
            ("DATABASE_URL", "sqlite:///:memory:"),
        ):
            result = subprocess.run(
                [sys.executable, "manage.py", "check", "--deploy", "--fail-level", "WARNING"],
                cwd=root,
                env={**base_env, key: value},
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(result.returncode, 0, key)
            self.assertIn("ImproperlyConfigured", result.stderr)
        result = subprocess.run(
            [sys.executable, "manage.py", "check", "--deploy", "--fail-level", "WARNING"],
            cwd=root,
            env=base_env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
