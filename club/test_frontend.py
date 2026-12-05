import io
import tempfile

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from wagtail.models import Page

from .models import MatchPage, PublicImage, PublicRosterMember, PublicTeamStaff, TeamPage


class ImportedFrontendTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.override = override_settings(MEDIA_ROOT=cls.directory.name)
        cls.override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.override.disable()
        cls.directory.cleanup()

    @classmethod
    def setUpTestData(cls):
        cache.clear()
        call_command("import_club_assets", publish=True, stdout=io.StringIO())

    def setUp(self):
        cache.clear()

    def test_import_is_idempotent_and_preserves_edits(self):
        before = (
            Page.objects.count(),
            PublicImage.objects.count(),
            PublicRosterMember.objects.count(),
        )
        team = TeamPage.objects.get(slug="primer-equipo-femenino")
        team.body = "<p>Edición posterior del club</p>"
        team.save_revision().publish()
        call_command("import_club_assets", publish=True, stdout=io.StringIO())
        team.refresh_from_db()
        self.assertIn("Edición posterior", team.body)
        self.assertEqual(
            before,
            (Page.objects.count(), PublicImage.objects.count(), PublicRosterMember.objects.count()),
        )

    def test_routes_render_real_resources_and_no_mockup_simulation(self):
        for path in (
            "/",
            "/equipos/",
            "/partidos/",
            "/club/",
            "/escuela/",
            "/tienda/",
            "/noticias/",
            "/patrocinadores/",
        ):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
            self.assertFalse(response.cookies, path)
            self.assertNotContains(response, "fonts.googleapis.com")
            self.assertNotContains(response, "Math.random")
            self.assertNotContains(response, "[RIVAL]")
        self.assertContains(self.client.get("/club/"), "2007")
        self.assertContains(self.client.get("/tienda/"), "no se realizan compras")
        self.assertContains(self.client.get("/escuela/"), "del 14 al 28 de agosto")

    def test_calendar_has_26_rounds_without_invented_times_or_results(self):
        self.assertEqual(MatchPage.objects.count(), 26)
        self.assertEqual(MatchPage.objects.filter(time_confirmed=True).count(), 0)
        self.assertEqual(MatchPage.objects.exclude(club_score=None).count(), 0)
        self.assertContains(self.client.get("/partidos/"), "Horario por confirmar")
        self.assertContains(self.client.get("/partidos/?vista=resultados"), "Resultado pendiente")

    def test_team_filter_and_news_filter_use_real_data(self):
        response = self.client.get("/equipos/?equipo=primer-equipo-masculino")
        self.assertContains(response, "Primera Nacional")
        self.assertNotContains(response, "Noelia Delfa")
        self.assertContains(self.client.get("/noticias/?categoria=academy"), "escuelas deportivas")

    def test_calendar_and_match_hide_metadata_from_an_unpublished_team(self):
        team = TeamPage.objects.get(slug="primer-equipo-femenino")
        team.sponsor_name = "DENOMINACION-EDITORIAL-DE-PRUEBA"
        team.save_revision().publish()
        match = MatchPage.objects.filter(team=team).earliest("starts_at")
        self.assertContains(self.client.get(match.url), team.sponsor_name)

        team.unpublish()
        for path in (match.url, "/partidos/", "/partidos/?vista=resultados", "/"):
            self.assertNotContains(self.client.get(path), team.sponsor_name)
        self.assertContains(self.client.get(match.url), "Equipo del club")
        response = self.client.get(f"/api/v2/pages/{match.pk}/")
        self.assertIsNone(response.json()["team"])

    def test_hidden_roster_and_staff_are_not_in_html_or_api(self):
        team = TeamPage.objects.get(slug="primer-equipo-femenino")
        PublicRosterMember.objects.create(page=team, name="PRIVATE-ROSTER", is_public=False)
        PublicTeamStaff.objects.create(
            page=team, role="PRIVATE-ROLE", name="PRIVATE-STAFF", is_public=False
        )
        team.save_revision().publish()
        for path in (team.url, f"/api/v2/pages/{team.pk}/"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertNotContains(response, "PRIVATE-ROSTER")
            self.assertNotContains(response, "PRIVATE-STAFF")
        roster = self.client.get(f"/api/v2/pages/{team.pk}/").json()["roster"]
        self.assertEqual(len(roster), 17)
        self.assertEqual(set(roster[0]), {"name", "number", "position", "portrait"})
