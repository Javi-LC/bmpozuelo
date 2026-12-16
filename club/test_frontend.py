import io
import tempfile
from datetime import date
from unittest.mock import patch

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase, override_settings
from wagtail.models import Page, Site

from .homepage import InstagramPostBlock
from .models import (
    ClubSettings,
    LegalPage,
    MatchPage,
    NewsPage,
    ProductPage,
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
        self.assertContains(self.client.get("/tienda/"), "Catálogo")
        self.assertContains(self.client.get("/escuela/"), "del 14 al 28 de agosto")

    def test_calendar_has_26_rounds_without_invented_times_or_results(self):
        self.assertEqual(MatchPage.objects.count(), 26)
        self.assertEqual(MatchPage.objects.filter(time_confirmed=True).count(), 0)
        self.assertEqual(MatchPage.objects.exclude(club_score=None).count(), 0)
        self.assertContains(self.client.get("/partidos/"), "Horario por confirmar")
        self.assertContains(self.client.get("/partidos/?vista=resultados"), "Resultado pendiente")

    def test_home_matchday_separates_the_latest_result_from_other_matches(self):
        with patch("club.presentation.timezone.localdate", return_value=date(2026, 12, 15)):
            pending = self.client.get("/")
            self.assertContains(pending, "Resultado pendiente")
            latest = pending.context["featured_match"]
            MatchPage.objects.filter(pk=latest.pk).update(
                status=MatchPage.Status.PLAYED, club_score=0, opponent_score=29
            )
            result = self.client.get("/")

        self.assertContains(result, "0 – 29")
        self.assertEqual(result.context["featured_match"].pk, latest.pk)
        self.assertNotIn(latest.pk, [match.pk for match in result.context["previous_matches"]])
        self.assertEqual(len(result.context["upcoming_matches"]), 3)
        self.assertContains(result, "Horario por confirmar")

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
        self.assertEqual(len(roster), 18)
        self.assertEqual(
            set(roster[0]),
            {
                "name",
                "number",
                "position",
                "portrait",
                "instagram",
                "birth_date",
                "birthplace",
                "country",
                "height_m",
                "weight_kg",
                "previous_club",
            },
        )

    def test_club_page_shows_history_honours_and_figures(self):
        response = self.client.get("/club/")
        self.assertContains(response, "Campeonas de España Cadete Femenino", count=2)
        self.assertContains(response, "Placa al Mérito Deportivo de la RFEBM")
        self.assertContains(response, "deportistas")
        self.assertContains(response, ">2022</div>", count=1)
        self.assertContains(response, "Debut en la Copa de S.M. la Reina")

    def test_teams_are_grouped_and_home_only_shows_featured(self):
        response = self.client.get("/equipos/")
        for label in ("Primeros equipos", "Formación", "Escuela"):
            self.assertContains(response, label)
        self.assertContains(response, "Prebenjamín mixto")
        home = self.client.get("/")
        self.assertContains(home, "Segundo equipo femenino")
        self.assertNotContains(home, "Prebenjamín mixto")
        youth = self.client.get("/equipos/?equipo=cadete-femenino")
        self.assertContains(youth, "proteger a los menores")
        self.assertNotContains(youth, "Noelia Delfa")

    def test_cluber_links_only_appear_when_configured(self):
        response = self.client.get("/")
        self.assertContains(response, 'href="/hazte-socio/"')
        self.assertNotContains(response, "COMPRAR ENTRADAS")
        self.assertContains(
            response, 'class="front-button front-header-cta" href="/partidos/#entradas"'
        )
        self.assertContains(self.client.get("/partidos/"), 'id="entradas"')
        config = ClubSettings.for_site(Site.objects.get(is_default_site=True))
        config.membership_url = "https://example.org/socios"
        config.tickets_url = "https://example.org/entradas"
        config.save()
        response = self.client.get("/")
        self.assertContains(response, "https://example.org/socios", count=4)
        self.assertNotContains(response, 'href="/hazte-socio/"')
        self.assertContains(
            response, 'class="front-button front-header-cta" href="https://example.org/entradas"'
        )
        match = MatchPage.objects.filter(home_game=True).earliest("starts_at")
        self.assertContains(self.client.get(match.url), "COMPRAR ENTRADAS")
        away = MatchPage.objects.filter(home_game=False).earliest("starts_at")
        self.assertNotContains(self.client.get(away.url), "COMPRAR ENTRADAS")

    def test_player_profile_shows_club_data_and_hides_private_members(self):
        team = TeamPage.objects.get(slug="primer-equipo-femenino")
        player = team.roster.get(number=13)
        response = self.client.get(player.get_url())
        self.assertContains(response, "Sol Azcune")
        self.assertContains(response, "1,82 m")
        self.assertContains(response, "Elda Prestigio")
        self.assertContains(response, "https://www.instagram.com/solazcune/")
        self.assertContains(response, "24 de febrero de 2000")
        self.assertContains(self.client.get(team.url), player.get_url())

        player.is_public = False
        player.save(update_fields=["is_public"])
        self.assertEqual(self.client.get(player.get_url()).status_code, 404)
        self.assertEqual(self.client.get(team.url + "jugadora/999999/").status_code, 404)

    def test_roster_blocks_known_minors_and_formation_profiles_in_html_and_api(self):
        team = TeamPage.objects.get(slug="primer-equipo-femenino")
        player = team.roster.get(number=13)
        profile_url = player.get_url()
        api_url = f"/api/v2/pages/{team.pk}/"
        private_name = "Nombre de prueba que debe quedar oculto"
        player.name = private_name
        player.birth_date = "2015-02-24"
        player.save(update_fields=["name", "birth_date"])
        self.assertEqual(self.client.get(profile_url).status_code, 404)
        self.assertNotContains(self.client.get(team.url), private_name)
        self.assertNotContains(self.client.get(api_url), private_name)
        self.assertNotContains(self.client.get("/"), private_name)

        player.birth_date = None
        player.save(update_fields=["birth_date"])
        TeamPage.objects.filter(pk=team.pk).update(group=TeamPage.Group.YOUTH)
        self.assertEqual(self.client.get(profile_url).status_code, 404)
        self.assertEqual(self.client.get(api_url).json()["roster"], [])

    def test_reimport_completes_blank_roster_fields_without_overwriting(self):
        team = TeamPage.objects.get(slug="primer-equipo-femenino")
        member = team.roster.get(number=4)
        member.country = ""
        member.birthplace = "Edición del club"
        member.save()
        call_command("import_club_assets", publish=True, stdout=io.StringIO())
        member.refresh_from_db()
        self.assertEqual(member.country, "Argentina")
        self.assertEqual(member.birthplace, "Edición del club")

    def test_sponsor_logos_link_to_their_website_or_club_page(self):
        response = self.client.get("/patrocinadores/")
        self.assertContains(response, 'href="https://www.soliss.es/"')
        self.assertContains(response, 'rel="sponsored noopener"')
        self.assertContains(response, "Informática Braulio")
        self.assertContains(response, "dosier-patrocinio-2026-2027.pdf")
        home = self.client.get("/")
        self.assertContains(home, 'href="https://www.uclm.es/"')

    def test_team_tiles_use_photos_or_designed_fallback(self):
        response = self.client.get("/")
        self.assertContains(response, "team-tile2-art")
        self.assertContains(response, "Las jugadoras hacen piña")

    def test_instagram_preview_is_downloaded_once_and_served_locally(self):
        from unittest import mock

        from .instagram import attach_previews

        config = ClubSettings.for_site(Site.objects.get(is_default_site=True))
        poster = PublicImage.objects.get(title="club-poster")
        with (
            override_settings(INSTAGRAM_PREVIEWS=True),
            mock.patch("club.instagram.public_preview", return_value=poster) as fetch,
        ):
            added = attach_previews(config)
            config.save()
            self.assertEqual(added, len(config.instagram_posts))
            attach_previews(config)
        self.assertEqual(fetch.call_count, len(config.instagram_posts))
        response = self.client.get("/")
        self.assertContains(response, 'class="instagram-thumb"', count=6)
        self.assertNotContains(response, "cdninstagram.com")

    def test_instagram_preview_rejects_foreign_hosts(self):
        from unittest import mock

        from .instagram import public_preview

        with mock.patch(
            "club.instagram.preview_source", return_value="https://example.org/photo.jpg"
        ):
            self.assertIsNone(
                public_preview("https://www.instagram.com/p/Dgmhn67RELb/", "club", "ref")
            )

    def test_calendar_feed_lists_published_matches_as_ics(self):
        response = self.client.get("/calendario/partidos.ics")
        self.assertEqual(response["Content-Type"], "text/calendar; charset=utf-8")
        body = response.content.decode()
        self.assertTrue(body.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertEqual(body.count("BEGIN:VEVENT"), 26)
        self.assertIn("DTSTART;VALUE=DATE:", body)
        self.assertTrue(all(len(line.encode()) <= 75 for line in body.split("\r\n")))
        match = MatchPage.objects.earliest("starts_at")
        match.time_confirmed = True
        match.save_revision().publish()
        single = self.client.get(f"/calendario/partido/{match.pk}.ics").content.decode()
        self.assertEqual(single.count("BEGIN:VEVENT"), 1)
        self.assertRegex(single, r"DTSTART:\d{8}T\d{6}Z")
        match.unpublish()
        self.assertEqual(self.client.get(f"/calendario/partido/{match.pk}.ics").status_code, 404)
        self.assertEqual(
            self.client.get("/calendario/partidos.ics?equipo=no-existe").status_code, 404
        )
        masculino = self.client.get("/calendario/partidos.ics?equipo=primer-equipo-masculino")
        self.assertNotIn("BEGIN:VEVENT", masculino.content.decode())

    def test_isquad_results_load_only_on_request_from_the_official_host(self):
        response = self.client.get("/partidos/")
        self.assertContains(response, "CARGAR RESULTADOS OFICIALES")
        self.assertContains(response, 'data-isquad="https://resultadosbalonmano.isquad.es/')
        self.assertNotContains(response, "<iframe")
        field = ClubSettings._meta.get_field("results_embed_url")
        with self.assertRaises(ValidationError):
            field.run_validators("https://example.org/competicion.php")
        match = MatchPage.objects.filter(home_game=True).earliest("starts_at")
        page = self.client.get(match.url)
        self.assertContains(page, f"/calendario/partido/{match.pk}.ics")
        self.assertContains(page, "CÓMO LLEGAR")

    def test_club_page_shows_squad_wall_and_school_lists_base_teams(self):
        club = self.client.get("/club/")
        self.assertContains(club, "Las Espartanas")
        self.assertContains(club, "squad-wall")
        self.assertContains(club, "Paula Quiles")
        school = self.client.get("/escuela/")
        self.assertContains(school, "Un equipo para cada edad")
        self.assertContains(school, "Cadete femenino")
        self.assertContains(school, "Prebenjamín mixto")
        self.assertNotContains(school, "Primer equipo femenino</b>")
        self.assertContains(school, "inscripcion-2026-2027.pdf")

    def test_custom_not_found_page(self):
        response = self.client.get("/esta-pagina-no-existe/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "FUERA DE BANDA", status_code=404)

    def test_footer_social_icons_follow_settings(self):
        config = ClubSettings.for_site(Site.objects.get(is_default_site=True))
        config.facebook_url = "https://www.facebook.com/ejemplo"
        config.youtube_url = ""
        config.save(update_fields=["facebook_url", "youtube_url"])
        response = self.client.get("/")
        self.assertContains(response, 'class="social-icons"')
        self.assertContains(response, 'aria-label="Facebook del club')
        self.assertContains(response, 'aria-label="Instagram del club')
        self.assertNotContains(response, 'aria-label="YouTube del club')

    def test_news_search_and_pagination(self):
        response = self.client.get("/noticias/?q=jornadas")
        self.assertContains(response, "1 resultado para")
        self.assertContains(response, "Las 26 jornadas")
        self.assertNotContains(response, "Liga Guerreras Iberdrola</h3>")
        empty = self.client.get("/noticias/?q=zzzzzz")
        self.assertContains(empty, "SIN RESULTADOS")
        self.assertContains(empty, "zzzzzz")
        with patch("club.presentation.NEWS_PER_PAGE", 1):
            total = NewsPage.objects.live().public().count()
            first = self.client.get("/noticias/")
            self.assertContains(first, f"página 1 de {total}")
            self.assertContains(first, 'aria-current="page"')
            self.assertContains(first, "pagina=2")
            last = self.client.get("/noticias/?pagina=99")
            self.assertContains(last, f"página {total} de {total}")
            self.assertEqual(self.client.get("/noticias/?pagina=abc").status_code, 200)

    def test_home_news_category_filters_the_grid_and_keeps_the_highlights(self):
        response = self.client.get("/?categoria=competition")
        self.assertContains(response, 'aria-current="true">Competición</a>')
        self.assertEqual(
            [story.slug for story in response.context["front_news_cards"]],
            ["plata-femenino-rumbo-a-cartagena", "victoria-del-plata-femenino"],
        )
        self.assertEqual(
            response.context["latest_news"][0].slug,
            "espartanas-liga-guerreras-2026-27",
        )
        self.assertEqual(
            [
                story.slug
                for story in self.client.get("/?categoria=events").context["front_news_cards"]
            ],
            ["una-cita-en-las-espartanas"],
        )
        self.assertEqual(
            self.client.get("/?categoria=inexistente").context["front_news_category"], ""
        )

    def test_legal_drafts_stay_unpublished_until_the_club_reviews_them(self):
        legal = LegalPage.objects.get(slug="cookies")
        self.assertFalse(legal.live)
        draft = legal.get_latest_revision_as_object()
        self.assertIn("sessionid", draft.body)
        self.assertNotIn("<table", draft.body)
        revisions = legal.revisions.count()
        call_command("import_club_assets", publish=True, stdout=io.StringIO())
        self.assertEqual(legal.revisions.count(), revisions)
        self.assertEqual(self.client.get("/cookies/").status_code, 404)

        draft.save_revision().publish()
        page = self.client.get("/cookies/")
        self.assertContains(page, "BORRADOR")
        self.assertContains(page, "Versión Borrador 0.1")
        self.assertContains(page, 'aria-current="page"')
        product = ProductPage.objects.filter(for_sale=True, variants__isnull=False).first()
        response = self.client.get(product.url)
        self.assertContains(response, "cookie técnica")
        self.assertContains(response, 'href="/cookies/">Más información')
        legal.refresh_from_db()
        legal.reviewed_on = date(2026, 12, 13)
        legal.save_revision().publish()
        self.assertNotContains(self.client.get("/cookies/"), "BORRADOR")
