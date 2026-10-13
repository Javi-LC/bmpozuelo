from axes.models import AccessAttempt
from django.contrib.auth import get_user_model
from django.test import TestCase


class AdminLoginTests(TestCase):
    def test_lockout_survives_ip_and_user_agent_rotation_and_does_not_store_password(self):
        user = get_user_model().objects.create_user("editor", password="correct-test-password")
        for i in range(5):
            self.client.post(
                "/admin/login/",
                {
                    "username": user.username,
                    "password": "wrong-secret-value",
                    "csrfmiddlewaretoken": "csrf-secret-value",
                },
                REMOTE_ADDR=f"192.0.2.{i}",
                HTTP_USER_AGENT=f"agent-{i}",
            )
        response = self.client.post(
            "/admin/login/",
            {"username": user.username, "password": "correct-test-password"},
            REMOTE_ADDR="192.0.2.99",
            HTTP_USER_AGENT="other-agent",
        )
        self.assertEqual(response.status_code, 429)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertTrue(AccessAttempt.objects.exists())
        for attempt in AccessAttempt.objects.all():
            self.assertIsNone(attempt.ip_address)
            self.assertNotIn("wrong-secret-value", attempt.post_data)
            self.assertNotIn("csrf-secret-value", attempt.post_data)

    def test_admin_avatars_do_not_contact_an_external_provider(self):
        from wagtail.admin.templatetags.wagtailadmin_tags import avatar_url

        user = get_user_model().objects.create_user("editor", email="editor@example.test")
        self.assertTrue(avatar_url(user).startswith("/static/"))

    def test_editorial_roles_have_separate_publication_permissions(self):
        from django.contrib.auth.models import Group
        from django.core.management import call_command

        call_command("bootstrap_club", verbosity=0)
        writers = Group.objects.get(name="Redacción del club")
        publishers = Group.objects.get(name="Publicación del club")
        self.assertFalse(
            writers.page_permissions.filter(permission__codename="publish_page").exists()
        )
        self.assertTrue(
            publishers.page_permissions.filter(permission__codename="publish_page").exists()
        )
