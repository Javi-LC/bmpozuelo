import io
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import mail, signing
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from wagtail.models import Site

from club.models import ClubSettings, LegalPage

from .forms import SALT
from .models import MembershipRequest, SponsorshipRequest, SupportSettings


@override_settings(SUPPORT_REQUIRES_PRIVACY_PAGE=False)
class SupportFormTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("bootstrap_club", stdout=io.StringIO())
        cls.site = Site.objects.get(is_default_site=True)
        config = ClubSettings.for_site(cls.site)
        config.contact_email = "club@example.org"
        config.save()

    def data(self, age=10, **overrides):
        return {
            "kind": "join",
            "full_name": "Ana Prueba",
            "email": "ana@example.org",
            "phone": "600 000 000",
            "message": "Hola",
            "adult": "on",
            "privacy": "on",
            "website": "",
            "started": signing.dumps(timezone.now().timestamp() - age, salt=SALT),
            **overrides,
        }

    def test_membership_request_is_saved_and_notice_has_no_personal_data(self):
        response = self.client.post("/hazte-socio/", self.data())
        self.assertRedirects(response, "/hazte-socio/gracias/")
        item = MembershipRequest.objects.get()
        self.assertEqual((item.full_name, item.status, item.site), ("Ana Prueba", "new", self.site))
        self.assertIsNotNone(item.privacy_accepted_at)
        self.assertEqual(mail.outbox[0].to, ["club@example.org"])
        self.assertNotIn("Ana", mail.outbox[0].body)
        self.assertNotIn("ana@example.org", mail.outbox[0].body)
        self.assertIn(reverse("membershiprequest:index"), mail.outbox[0].body)

    def test_sponsorship_request_is_saved(self):
        data = self.data(company="Empresa Prueba", interest="shirt")
        response = self.client.post("/patrocinar/", data)
        self.assertRedirects(response, "/patrocinar/gracias/")
        self.assertEqual(SponsorshipRequest.objects.get().interest, "shirt")

    def test_required_fields_are_explained_and_keep_input(self):
        data = self.data(email="mal", phone="123", full_name="Ana Escrita")
        del data["privacy"], data["adult"]
        response = self.client.post("/hazte-socio/", data)
        self.assertEqual(
            set(response.context["form"].errors), {"email", "phone", "privacy", "adult"}
        )
        self.assertContains(response, 'value="Ana Escrita"')
        self.assertContains(response, 'aria-describedby="id_email_error"')
        self.assertContains(response, 'id="id_email_error"')
        self.assertFalse(MembershipRequest.objects.exists())

    def test_honeypot_and_signed_time_block_robots(self):
        self.client.post("/hazte-socio/", self.data(website="https://spam.example"))
        self.client.post("/hazte-socio/", self.data(started="falso"))
        self.client.post("/hazte-socio/", self.data(age=0))
        self.client.post("/hazte-socio/", self.data(age=25 * 60 * 60, started=""))
        self.assertFalse(MembershipRequest.objects.exists())
        self.assertEqual(mail.outbox, [])

    def test_rejected_time_gets_a_fresh_mark(self):
        response = self.client.post("/hazte-socio/", self.data(started="falso"))
        self.assertNotContains(response, 'value="falso"')
        self.assertContains(response, "Inténtalo de nuevo")

    def test_repeated_requests_are_limited_per_email(self):
        for _ in range(4):
            response = self.client.post("/hazte-socio/", self.data(email="ANA@example.org"))
        self.assertContains(response, "Ya hemos recibido varias solicitudes")
        self.assertEqual(MembershipRequest.objects.count(), 3)

    def test_csrf_is_required(self):
        response = Client(enforce_csrf_checks=True).post("/hazte-socio/", self.data())
        self.assertEqual(response.status_code, 403)

    def test_mail_failure_does_not_lose_the_request(self):
        with (
            patch("support.views.send_mail", side_effect=OSError),
            self.assertLogs("support.views", "ERROR") as logs,
        ):
            response = self.client.post("/hazte-socio/", self.data())
        self.assertEqual(response.status_code, 302)
        self.assertEqual(MembershipRequest.objects.count(), 1)
        self.assertNotIn("ana@example.org", str(logs.output))

    def test_forms_need_published_privacy_page(self):
        with override_settings(SUPPORT_REQUIRES_PRIVACY_PAGE=True):
            self.assertContains(
                self.client.get("/hazte-socio/"), "El formulario no está disponible"
            )
            self.assertEqual(self.client.post("/hazte-socio/", self.data()).status_code, 403)
            LegalPage.objects.get(kind="privacy").get_latest_revision().publish()
            self.assertContains(self.client.get("/hazte-socio/"), 'name="full_name"')
            self.assertContains(self.client.get("/patrocinar/"), 'href="/privacidad/"')

    def test_club_can_close_each_form(self):
        config = SupportSettings.for_site(self.site)
        config.membership_open = False
        config.save()
        self.assertNotContains(self.client.get("/hazte-socio/"), 'name="full_name"')
        self.assertContains(self.client.get("/patrocinar/"), 'name="company"')

    def test_old_requests_are_pruned(self):
        self.client.post("/hazte-socio/", self.data())
        self.client.post("/hazte-socio/", self.data(email="otra@example.org"))
        MembershipRequest.objects.filter(email="ana@example.org").update(
            created_at=timezone.now() - timedelta(days=366)
        )
        call_command("prune_operational_data", stdout=io.StringIO())
        self.assertEqual(MembershipRequest.objects.get().email, "otra@example.org")

    def test_panel_requires_permission_and_does_not_allow_creation(self):
        self.client.post("/hazte-socio/", self.data())
        item = MembershipRequest.objects.get()
        index = reverse("membershiprequest:index")
        edit = reverse("membershiprequest:edit", args=[item.pk])
        user = get_user_model().objects.create_user("persona", password="clave-de-prueba-larga")
        user.groups.add(Group.objects.get(name="Redacción del club"))
        self.client.force_login(user)
        self.assertNotEqual(self.client.get(index).status_code, 200)
        user.groups.add(Group.objects.get(name="Socios y patrocinio"))
        self.assertContains(self.client.get(index), "Ana Prueba")
        self.assertContains(self.client.get(edit), "ana@example.org")
        self.client.post(edit, {"status": "contacted", "internal_notes": "", "email": "x@x.es"})
        item.refresh_from_db()
        self.assertEqual((item.status, item.email), ("contacted", "ana@example.org"))
        self.assertNotEqual(
            self.client.get(reverse("membershiprequest:add")).status_code,
            200,
        )
