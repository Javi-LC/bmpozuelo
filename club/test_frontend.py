import io
import tempfile

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase, override_settings
from wagtail.models import Page, Site

from .homepage import InstagramPostBlock
from .models import (
    ClubSettings,
    MatchPage,
    PublicImage,
    PublicRosterMember,
    PublicTeamStaff,
    TeamPage,
)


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

    def test_instagram_selection_has_local_previews_and_keeps_editorial_changes(self):
        response = self.client.get("/")
        self.assertContains(response, "Plata en el Global Tour de Omán")
        self.assertContains(response, "data-instagram-link", count=6)
        self.assertContains(response, "data-instagram-more")
        self.assertNotContains(response, "<iframe")
        self.assertNotContains(response, "instagram.com/embed.js")

        config = ClubSettings.for_site(Site.objects.get(is_default_site=True))
        poster = PublicImage.objects.get(title="club-poster")
        config.instagram_posts[0].value["image"] = poster
        config.save(update_fields=["instagram_posts"])
        self.assertContains(self.client.get("/"), 'class="instagram-thumb"', count=1)

        poster.approved_for_publication = False
        poster.save(update_fields=["approved_for_publication"])
        response = self.client.get("/")
        self.assertNotContains(response, 'class="instagram-thumb"')
        self.assertContains(response, "Plata en el Global Tour de Omán")

        config.instagram_posts = []
        config.save(update_fields=["instagram_posts"])
        call_command("import_club_assets", publish=True, stdout=io.StringIO())
        response = self.client.get("/")
        self.assertContains(response, "El club en Instagram")
        self.assertNotContains(response, "data-instagram-link")

    def test_instagram_url_field_rejects_other_hosts_and_non_post_links(self):
        field = InstagramPostBlock().child_blocks["url"]
        post = "https://www.instagram.com/bmpozuelocva/reel/DclRQSzM5nZ/?igsh=abc"
        self.assertEqual(field.clean(post), post)
        for invalid in (
            "https://www.instagram.com/bmpozuelocva/",
            "https://www.instagram.com.example.org/p/Dgmhn67RELb/",
            "http://www.instagram.com/p/Dgmhn67RELb/",
        ):
            with self.subTest(url=invalid), self.assertRaises(ValidationError):
                field.clean(invalid)

    def test_challenge_only_uses_public_goalkeepers_with_approved_portraits(self):
        team = TeamPage.objects.get(slug="primer-equipo-femenino")
        first = team.roster.get(number=1)
        second = team.roster.get(number=17)

        response = self.client.get("/")
        self.assertContains(response, f'data-keeper-name="{first.name}"')
        self.assertContains(response, f'data-keeper-name="{second.name}"')
        self.assertContains(response, "data-keeper-portrait", count=2)

        first.is_public = False
        first.save(update_fields=["is_public"])
        response = self.client.get("/")
        self.assertNotContains(response, f'data-keeper-name="{first.name}"')
        self.assertContains(response, f'data-keeper-name="{second.name}"')
        self.assertContains(response, "data-keeper-portrait", count=1)

        second.portrait.approved_for_publication = False
        second.portrait.save(update_fields=["approved_for_publication"])
        response = self.client.get("/")
        self.assertNotContains(response, f'data-keeper-name="{second.name}"')
        self.assertNotContains(response, "throw-keeper-photo")
        self.assertContains(response, "throw-keeper-figure")

        second.portrait.approved_for_publication = True
        second.portrait.save(update_fields=["approved_for_publication"])
        team.unpublish()
        self.assertNotContains(self.client.get("/"), "throw-keeper-photo")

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
