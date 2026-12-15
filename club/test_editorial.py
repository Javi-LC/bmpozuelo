from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from wagtail.models import Page

from .models import HomePage, InfoPage, NewsPage, ProductPage, SectionPage


class EditorialToolsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("bootstrap_club", verbosity=0)
        cls.home = HomePage.objects.get()
        cls.news = SectionPage.objects.child_of(cls.home).get(section="news")
        cls.shop = cls.home.add_child(
            instance=InfoPage(title="Tienda", slug="tienda", purpose="shop")
        )

    def test_dashboard_links_to_editorial_forms(self):
        administrator = get_user_model().objects.create_superuser(
            username="admin-pruebas", password=None
        )
        self.client.force_login(administrator, backend="django.contrib.auth.backends.ModelBackend")
        dashboard = self.client.get(reverse("wagtailadmin_home"))
        for label, model, parent in (
            ("Nueva noticia", "newspage", self.news),
            ("Nuevo producto", "productpage", self.shop),
        ):
            target = reverse("wagtailadmin_pages:add", args=["club", model, parent.pk])
            self.assertContains(dashboard, label)
            self.assertContains(dashboard, target)
            self.assertEqual(self.client.get(target).status_code, 200)

        forbidden = reverse("wagtailadmin_pages:add", args=["club", "productpage", self.news.pk])
        self.assertFalse(ProductPage.can_create_at(self.news))
        self.assertRedirects(
            self.client.get(forbidden), reverse("wagtailadmin_home"), fetch_redirect_response=False
        )

    def test_published_catalog_uses_editorial_order_and_excludes_drafts(self):
        first = self.shop.add_child(
            instance=ProductPage(title="Bufanda del club", slug="bufanda", price="12.50")
        )
        second = self.shop.add_child(
            instance=ProductPage(title="Camiseta del club", slug="camiseta")
        )
        draft = self.shop.add_child(
            instance=ProductPage(title="Producto en borrador", slug="borrador", live=False)
        )
        second.move(first, pos="left")

        catalog = self.client.get("/tienda/")
        self.assertContains(catalog, "12,50 €")
        self.assertLess(
            catalog.content.index(b"Camiseta del club"), catalog.content.index(b"Bufanda del club")
        )
        self.assertNotContains(catalog, draft.title)
        self.assertEqual(self.client.get("/tienda/borrador/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/v2/pages/{draft.pk}/").status_code, 404)
        details = self.client.get(f"/api/v2/pages/{first.pk}/").json()
        self.assertEqual(details["price"], "12.50")

        self.shop.unpublish()
        self.assertEqual(self.client.get("/tienda/bufanda/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/v2/pages/{first.pk}/").status_code, 404)

    def test_published_homepage_blocks_and_news_follow_editorial_order(self):
        for title, slug, priority in (
            ("Noticia normal", "normal", None),
            ("Noticia prioritaria", "prioritaria", 1),
        ):
            self.news.add_child(
                instance=NewsPage(
                    title=title, slug=slug, display_order=priority, body="<p>Texto</p>"
                )
            )
        default_home = self.client.get("/")
        self.assertContains(default_home, "Nuestros equipos")
        self.assertLess(
            default_home.content.index(b'id="front-current-title"'),
            default_home.content.index(b"Calendario pendiente"),
        )
        self.home.homepage_sections = [
            ("text", {"heading": "Aviso del club", "body": "<p>Texto del aviso</p>"}),
            ("news", None),
        ]
        revision = self.home.save_revision()
        self.assertNotContains(self.client.get("/"), "Aviso del club")
        revision.publish()
        response = self.client.get("/")
        self.assertContains(response, "<p>Texto del aviso</p>", html=True)
        self.assertNotContains(response, "Nuestros equipos")
        self.assertLess(
            response.content.index(b"Aviso del club"),
            response.content.index(b'id="front-current-title"'),
        )
        for route in ("/", "/noticias/"):
            content = self.client.get(route).content
            self.assertLess(content.index(b"Noticia prioritaria"), content.index(b"Noticia normal"))
        api = self.client.get(f"/api/v2/pages/{Page.objects.get(slug='prioritaria').pk}/").json()
        self.assertNotIn("display_order", api)
