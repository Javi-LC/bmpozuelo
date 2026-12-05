import io
import json
import re
import tempfile
from contextlib import redirect_stdout
from xml.etree import ElementTree

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image as PillowImage
from wagtail.models import Collection, Page, PageViewRestriction, Site

from .models import HomePage, LegalPage, MatchPage, NewsPage, PublicImage, SectionPage, TeamPage


class ClubBaseTests(TestCase):
    def setUp(self):
        # La caché de rendiciones persiste mientras TestCase reutiliza los IDs de la BD.
        cache.clear()

    @classmethod
    def setUpTestData(cls):
        call_command("bootstrap_club", stdout=io.StringIO())
        cls.home = HomePage.objects.get()
        cls.news_section = SectionPage.objects.get(section="news")
        cls.teams_section = SectionPage.objects.get(section="teams")
        cls.matches_section = SectionPage.objects.get(section="matches")
        cls.news = cls.news_section.add_child(
            instance=NewsPage(
                title="Noticia pública",
                slug="publica",
                body="<p>Contenido publicado</p>",
                live=False,
            )
        )
        cls.news.save_revision().publish()
        cls.draft = cls.news_section.add_child(
            instance=NewsPage(title="BORRADOR CONFIDENCIAL", slug="borrador", live=False)
        )
        cls.draft.save_revision()

    def detail(self, page):
        return self.client.get(f"/api/v2/pages/{page.pk}/")

    def test_bootstrap_is_idempotent_and_preserves_edits(self):
        self.home.introduction = "Contenido del club"
        self.home.save()
        count = Page.objects.count()
        call_command("bootstrap_club", stdout=io.StringIO())
        self.home.refresh_from_db()
        self.assertEqual(Page.objects.count(), count)
        self.assertEqual(self.home.introduction, "Contenido del club")
        self.assertEqual(get_user_model().objects.count(), 0)

    def test_legal_content_starts_unpublished(self):
        self.assertEqual(LegalPage.objects.count(), 4)
        self.assertFalse(LegalPage.objects.live().exists())

    def test_public_api_lists_only_published_news(self):
        response = self.client.get("/api/v2/pages/?type=club.NewsPage&fields=body")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([p["id"] for p in response.json()["items"]], [self.news.pk])
        self.assertEqual(self.detail(self.draft).status_code, 404)

    def test_api_reads_live_revision(self):
        page = NewsPage.objects.get(pk=self.news.pk)
        page.body = "<p>NUEVA REVISION PRIVADA</p>"
        page.save_revision()
        response = self.detail(self.news)
        self.assertContains(response, "Contenido publicado")
        self.assertNotContains(response, "NUEVA REVISION PRIVADA")

    def test_restricted_ancestor_hides_descendants(self):
        PageViewRestriction.objects.create(page=self.news_section, restriction_type="login")
        self.assertEqual(self.detail(self.news).status_code, 404)
        self.assertEqual(self.client.get("/api/v2/pages/?type=club.NewsPage").json()["items"], [])

    def test_unpublished_section_hides_live_descendants(self):
        self.news_section.unpublish()
        self.news.refresh_from_db()
        self.assertTrue(self.news.live)
        self.assertEqual(self.detail(self.news).status_code, 404)
        self.assertEqual(self.client.get("/api/v2/pages/?type=club.NewsPage").json()["items"], [])

    def test_public_api_never_unlocks_private_content_for_admin_session(self):
        admin = get_user_model().objects.create_superuser(
            "editor", "editor@example.test", "password"
        )
        self.client.force_login(admin, backend="django.contrib.auth.backends.ModelBackend")
        PageViewRestriction.objects.create(page=self.news, restriction_type="login")
        self.assertEqual(self.detail(self.news).status_code, 404)
        self.assertEqual(self.detail(self.draft).status_code, 404)

    def test_public_api_never_unlocks_password_restriction(self):
        restriction = PageViewRestriction.objects.create(
            page=self.news_section, restriction_type="password", password="pass"
        )
        session = self.client.session
        session["passed_page_view_restrictions"] = [restriction.pk]
        session.save()
        self.assertEqual(self.detail(self.news).status_code, 404)

    def test_other_site_content_is_not_exposed(self):
        other_root = Page.get_first_root_node().add_child(
            instance=Page(title="Otro sitio", slug="otro")
        )
        other = other_root.add_child(instance=Page(title="Contenido externo", slug="externo"))
        Site.objects.create(hostname="other.example.test", root_page=other_root)
        self.assertEqual(self.detail(other).status_code, 404)
        self.assertEqual(
            self.client.get(f"/api/v2/pages/{other.pk}/?site=other.example.test").status_code, 400
        )
        self.assertEqual(
            self.client.get("/api/v2/pages/?site=unknown.example.test").status_code, 400
        )

    def test_club_metadata_exposes_only_explicit_public_fields(self):
        response = self.client.get("/api/v2/club/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            set(response.json()),
            {
                "club_name",
                "legal_name",
                "tax_id",
                "address",
                "registry",
                "contact_email",
                "privacy_email",
            },
        )
        self.assertEqual(self.client.post("/api/v2/club/", {}).status_code, 405)
        self.assertFalse(response.cookies)

    def test_public_api_is_read_only_and_has_no_media_inventory(self):
        self.assertEqual(self.client.post("/api/v2/pages/", {}).status_code, 405)
        self.assertEqual(self.client.delete(f"/api/v2/pages/{self.news.pk}/").status_code, 405)
        self.assertEqual(self.client.get("/api/v2/images/").status_code, 404)
        self.assertEqual(self.client.get("/api/v2/documents/").status_code, 404)

    def test_public_pages_and_api_do_not_set_cookies(self):
        for path in ("/", "/noticias/", "/api/v2/pages/", "/health/live/", "/health/ready/"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
            self.assertFalse(response.cookies, path)
            self.assertEqual(response["X-Content-Type-Options"], "nosniff")

    def test_public_metadata_has_editable_canonical_open_graph_and_safe_schema(self):
        page = NewsPage.objects.get(pk=self.news.pk)
        page.seo_title = "Titular SEO editado"
        page.search_description = "Descripción editorial para buscadores"
        page.title = '</script><script>alert("x")</script>'
        page.save_revision().publish()

        response = self.client.get(f"/noticias/{page.slug}/?categoria=club")
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response, 'name="description" content="Descripción editorial para buscadores"'
        )
        self.assertContains(response, 'property="og:title" content="Titular SEO editado"')
        self.assertContains(response, 'name="robots" content="noindex,follow"')
        canonical = response.content.decode()
        self.assertIn(f'href="http://localhost:8000/noticias/{page.slug}/"', canonical)
        self.assertNotIn('</script><script>alert("x")</script>', canonical)
        script = re.search(
            r'<script type="application/ld\+json">(.*?)</script>', canonical, re.DOTALL
        )
        self.assertIsNotNone(script)
        schema = json.loads(script.group(1))
        self.assertEqual(schema["@context"], "https://schema.org")
        self.assertEqual(schema["@graph"][1]["@type"], "NewsArticle")
        self.assertEqual(schema["@graph"][1]["headline"], page.title)

    def test_not_found_page_is_not_advertised_as_indexable(self):
        response = self.client.get("/ruta-inexistente/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, 'name="robots" content="noindex,follow"', status_code=404)
        self.assertNotContains(response, 'rel="canonical"', status_code=404)
        self.assertNotContains(response, 'type="application/ld+json"', status_code=404)

    def test_sitemap_and_robots_only_advertise_public_site_pages(self):
        sitemap = self.client.get("/sitemap.xml")
        self.assertEqual(sitemap.status_code, 200)
        self.assertEqual(sitemap["Content-Type"], "application/xml; charset=utf-8")
        root = ElementTree.fromstring(sitemap.content)
        locations = [
            node.text
            for node in root.findall(
                "{http://www.sitemaps.org/schemas/sitemap/0.9}url/"
                "{http://www.sitemaps.org/schemas/sitemap/0.9}loc"
            )
        ]
        self.assertIn(f"http://localhost:8000/noticias/{self.news.slug}/", locations)
        self.assertNotIn(f"http://localhost:8000/noticias/{self.draft.slug}/", locations)
        PageViewRestriction.objects.create(page=self.news_section, restriction_type="login")
        restricted_sitemap = self.client.get("/sitemap.xml").content.decode()
        self.assertNotIn(f"http://localhost:8000/noticias/{self.news.slug}/", restricted_sitemap)
        PageViewRestriction.objects.filter(page=self.news_section).delete()

        other_root = Page.get_first_root_node().add_child(
            instance=Page(title="Otro sitio", slug="otro-seo")
        )
        other_page = other_root.add_child(
            instance=Page(title="Página externa", slug="pagina-externa-seo")
        )
        Site.objects.create(hostname="other.example.test", root_page=other_root)
        self.assertNotIn(
            f"http://localhost:8000/{other_root.slug}/{other_page.slug}/",
            self.client.get("/sitemap.xml").content.decode(),
        )

        self.news_section.unpublish()
        sitemap = self.client.get("/sitemap.xml")
        self.assertNotIn(
            f"http://localhost:8000/noticias/{self.news.slug}/", sitemap.content.decode()
        )

        robots = self.client.get("/robots.txt")
        self.assertEqual(robots.status_code, 200)
        self.assertIn("Disallow: /admin/", robots.content.decode())
        self.assertIn("Disallow: /api/", robots.content.decode())
        self.assertIn("Sitemap: http://localhost:8000/sitemap.xml", robots.content.decode())

    def test_sports_event_schema_uses_only_confirmed_match_time_and_public_team(self):
        team = self.teams_section.add_child(
            instance=TeamPage(
                title="Equipo público",
                slug="equipo-schema",
                category="Senior",
                season="2026/2027",
                live=False,
            )
        )
        team.save_revision().publish()
        match = self.matches_section.add_child(
            instance=MatchPage(
                title="Partido de prueba",
                slug="partido-schema",
                team=team,
                opponent="Rival de prueba",
                venue="Pabellón público",
                starts_at=timezone.now(),
                home_game=True,
                time_confirmed=False,
                live=False,
            )
        )
        match.save_revision().publish()

        response = self.client.get(f"/partidos/{match.slug}/")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        script = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.DOTALL)
        schema = json.loads(script.group(1))["@graph"][1]
        self.assertEqual(schema["@type"], "SportsEvent")
        self.assertRegex(schema["startDate"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(schema["homeTeam"]["name"], team.title)
        self.assertEqual(schema["awayTeam"]["name"], match.opponent)

    def test_limits_and_unknown_fields(self):
        self.assertEqual(self.client.get("/api/v2/pages/?limit=51").status_code, 400)
        self.assertEqual(self.client.get("/api/v2/pages/?fields=rights_reference").status_code, 400)

    def make_image(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        override = override_settings(MEDIA_ROOT=directory.name)
        override.enable()
        self.addCleanup(override.disable)
        buffer = io.BytesIO()
        PillowImage.new("RGB", (20, 20)).save(buffer, format="JPEG")
        return PublicImage.objects.create(
            title="Imagen autorizada",
            width=20,
            height=20,
            file=SimpleUploadedFile("club.jpg", buffer.getvalue(), content_type="image/jpeg"),
            collection=Collection.get_first_root_node(),
            credit="Autor",
            rights_reference="LIC-001",
            approved_for_publication=True,
        )

    def test_original_images_are_private_and_renditions_can_be_revoked(self):
        image = self.make_image()
        rendition = image.get_rendition("max-1600x1600|format-webp")
        self.assertEqual(self.client.get(image.file.url).status_code, 404)
        response = self.client.get(rendition.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertTrue(b"".join(response.streaming_content))
        image.approved_for_publication = False
        image.full_clean()
        image.save()
        self.assertEqual(self.client.get(rendition.url).status_code, 404)

    def test_image_api_exposes_rendition_not_rights_reference(self):
        image = self.make_image()
        page = NewsPage.objects.get(pk=self.news.pk)
        page.image, page.image_alt = image, "Descripción de la imagen"
        page.save_revision().publish()
        response = self.detail(page)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "LIC-001")
        self.assertNotContains(response, "original_images")
        self.assertEqual(response.json()["image"]["credit"], "Autor")

    def test_new_image_requires_approval(self):
        image = PublicImage(title="Sin autorización")
        with self.assertRaises(ValidationError), redirect_stdout(io.StringIO()):
            image.clean()

    def test_new_image_requires_alt_text_when_used(self):
        image = self.make_image()
        self.news.image = image
        with self.assertRaises(ValidationError):
            self.news.clean()

    def test_season_and_match_validation(self):
        team = self.teams_section.add_child(
            instance=TeamPage(
                title="Equipo", slug="equipo", category="Senior", season="2026/2027", live=False
            )
        )
        team.season = "2026/2028"
        with self.assertRaises(ValidationError):
            team.clean()
        match = MatchPage(
            title="Partido",
            team=team,
            opponent="Rival",
            venue="Pabellón",
            starts_at=timezone.now(),
            status="played",
        )
        with self.assertRaises(ValidationError):
            match.clean()
        match.club_score, match.opponent_score = 0, 0
        match.clean()
        match.status = "scheduled"
        with self.assertRaises(ValidationError):
            match.clean()

    def test_match_does_not_expose_private_team(self):
        team = self.teams_section.add_child(
            instance=TeamPage(
                title="EQUIPO PRIVADO",
                slug="privado",
                category="Senior",
                season="2026/2027",
                live=False,
            )
        )
        match = self.matches_section.add_child(
            instance=MatchPage(
                title="Partido",
                slug="partido",
                team=team,
                opponent="Rival",
                venue="Pabellón",
                starts_at=timezone.now(),
                live=False,
            )
        )
        match.save_revision().publish()
        response = self.detail(match)
        self.assertIsNone(response.json()["team"])
        self.assertNotContains(response, "EQUIPO PRIVADO")
