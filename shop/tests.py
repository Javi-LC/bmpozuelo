import io
import tempfile
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from club.models import ProductPage, ProductVariant

from .models import Order
from .payments import order_token


class ShopFlowTests(TestCase):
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
        cls.shirt = ProductPage.objects.get(slug="camiseta-iberdrola-roja")
        cls.polo = ProductPage.objects.get(slug="polo-negro")
        cls.donation = ProductPage.objects.get(slug="donacion")

    def add(self, product, **data):
        return self.client.post(product.url, data)

    def variant(self, product, label="M"):
        return product.variants.get(label=label)

    def checkout(self, **overrides):
        data = {
            "full_name": "Ana Prueba",
            "email": "ana@example.org",
            "phone": "600000000",
            "delivery": "pickup",
            "privacy": "on",
        }
        data.update(overrides)
        return self.client.post(reverse("shop:checkout"), data)

    def test_catalog_lists_products_with_member_prices(self):
        response = self.client.get("/tienda/")
        self.assertContains(response, "Camiseta Liga Guerreras Iberdrola")
        self.assertContains(response, "25,00 €")
        self.assertContains(response, "Guía de tallas")
        self.assertFalse(response.cookies)
        filtered = self.client.get("/tienda/?categoria=training")
        self.assertContains(filtered, "Camiseta de entrenamiento")
        self.assertNotContains(filtered, "Chándal oficial")

    @override_settings(SHOP_DEMO_ORDERS=False)
    def test_public_catalog_cannot_create_or_pay_demo_orders(self):
        response = self.client.get(self.shirt.url)
        self.assertContains(response, "Los pedidos en línea aún no están disponibles")
        self.assertNotContains(response, "AÑADIR AL CARRITO")
        self.assertFalse(response.cookies)
        self.assertEqual(self.add(self.shirt, variant=self.variant(self.shirt).pk).status_code, 404)
        self.assertEqual(self.client.get(reverse("shop:cart")).status_code, 404)
        self.assertEqual(self.checkout().status_code, 404)
        self.assertEqual(self.client.get(reverse("shop:order", args=["demo"])).status_code, 404)
        self.assertEqual(
            self.client.post(reverse("shop:gateway", args=["demo"]), {"action": "pay"}).status_code,
            404,
        )
        self.assertFalse(Order.objects.exists())

    def test_full_purchase_with_size_personalization_and_member_price(self):
        response = self.add(
            self.shirt,
            variant=self.variant(self.shirt).pk,
            quantity=2,
            personalization_name="laguna",
            personalization_number=3,
            price="0.01",
        )
        self.assertRedirects(response, reverse("shop:cart"))
        self.client.post(reverse("shop:cart"), {"member": "1"})
        cart = self.client.get(reverse("shop:cart"))
        self.assertContains(cart, "LAGUNA")
        self.assertContains(cart, "54,00 €")

        response = self.checkout(member_number="1234")
        order = Order.objects.get()
        self.assertEqual(order.total, Decimal("54.00"))
        self.assertTrue(order.is_member)
        self.assertEqual(order.status, Order.Status.PENDING)
        self.assertRedirects(response, reverse("shop:gateway", args=[order_token(order)]))

        response = self.client.post(
            reverse("shop:gateway", args=[order_token(order)]), {"action": "pay"}
        )
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.PAID)
        self.assertTrue(order.payment_reference.startswith("SIM-"))
        self.assertRedirects(response, reverse("shop:order", args=[order_token(order)]))
        order_page = self.client.get(reverse("shop:order", args=[order_token(order)]))
        self.assertIn("no-store", order_page.headers["Cache-Control"])
        self.assertEqual(order_page.headers["Referrer-Policy"], "no-referrer")
        self.assertEqual(order_page.headers["X-Robots-Tag"], "noindex")
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn(order.reference, mail.outbox[0].subject)
        line = order.lines.get()
        self.assertEqual((line.personalization_name, line.personalization_number), ("LAGUNA", 3))
        self.assertEqual(self.client.get(reverse("shop:cart")).context["lines"], [])

    def test_member_price_requires_member_number(self):
        self.add(self.polo, variant=self.variant(self.polo).pk, quantity=1)
        self.client.post(reverse("shop:cart"), {"member": "1"})
        response = self.checkout()
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Order.objects.exists())

    def test_no_shipping_inside_ciudad_real_province(self):
        self.add(self.polo, variant=self.variant(self.polo).pk, quantity=1)
        response = self.checkout(
            delivery="shipping",
            address="Calle Real 1",
            city="Pozuelo de Calatrava",
            postal_code="13179",
            province="Ciudad Real",
        )
        self.assertContains(response, "No hacemos envíos dentro de la provincia")
        self.assertFalse(Order.objects.exists())

        self.checkout(
            delivery="shipping",
            address="Gran Vía 1",
            city="Madrid",
            postal_code="28013",
            province="Madrid",
        )
        order = Order.objects.get()
        self.assertEqual(order.shipping_cost, Decimal("6.00"))
        self.assertEqual(order.total, Decimal("36.00"))

    def test_cancel_keeps_cart_and_tampered_token_is_rejected(self):
        self.add(self.polo, variant=self.variant(self.polo).pk, quantity=1)
        self.checkout()
        order = Order.objects.get()
        token = order_token(order)
        self.assertEqual(
            self.client.get(reverse("shop:gateway", args=[token + "x"])).status_code, 404
        )
        self.client.post(reverse("shop:gateway", args=[token]), {"action": "cancel"})
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.CANCELLED)
        self.assertEqual(len(self.client.get(reverse("shop:cart")).context["lines"]), 1)

    def test_stock_is_reserved_on_payment_and_sold_out_sizes_disappear(self):
        variant = self.variant(self.polo, "L")
        variant.stock = 1
        variant.save()
        self.add(self.polo, variant=variant.pk, quantity=1)
        self.checkout()
        order = Order.objects.get()
        self.client.post(reverse("shop:gateway", args=[order_token(order)]), {"action": "pay"})
        variant.refresh_from_db()
        self.assertEqual(variant.stock, 0)
        response = self.client.get(self.polo.url)
        self.assertNotContains(response, f'value="{variant.pk}"')
        response = self.add(self.polo, variant=variant.pk, quantity=1)
        self.assertEqual(response.status_code, 400)

    def test_payment_fails_cleanly_when_stock_runs_out(self):
        variant = self.variant(self.polo, "S")
        variant.stock = 2
        variant.save()
        self.add(self.polo, variant=variant.pk, quantity=2)
        self.checkout()
        ProductVariant.objects.filter(pk=variant.pk).update(stock=1)
        order = Order.objects.get()
        self.client.post(reverse("shop:gateway", args=[order_token(order)]), {"action": "pay"})
        order.refresh_from_db()
        variant.refresh_from_db()
        self.assertEqual(order.status, Order.Status.CANCELLED)
        self.assertIsNone(order.paid_at)
        self.assertEqual(variant.stock, 1)

    def test_donation_uses_free_amount_with_minimum_and_email_delivery(self):
        response = self.add(self.donation, amount="2.00")
        self.assertEqual(response.status_code, 400)
        self.add(self.donation, amount="25.00")
        response = self.client.get(reverse("shop:checkout"))
        self.assertNotContains(response, 'name="postal_code"')
        self.checkout(delivery="")
        order = Order.objects.get()
        self.assertEqual(order.delivery, Order.Delivery.EMAIL)
        self.assertEqual(order.total, Decimal("25.00"))

    def test_size_is_required_and_personalization_only_where_allowed(self):
        response = self.add(self.polo, quantity=1)
        self.assertContains(response, "Elige una talla", status_code=400)
        self.add(
            self.polo,
            variant=self.variant(self.polo).pk,
            quantity=1,
            personalization_name="NOMBRE",
        )
        line = self.client.get(reverse("shop:cart")).context["lines"][0]
        self.assertFalse(line.personalized)
        self.assertEqual(line.total, Decimal("30.00"))

    def test_unpublished_product_drops_out_of_cart(self):
        self.add(self.polo, variant=self.variant(self.polo).pk, quantity=1)
        self.polo.unpublish()
        self.assertEqual(self.client.get(reverse("shop:cart")).context["lines"], [])
        self.assertRedirects(self.client.get(reverse("shop:checkout")), reverse("shop:cart"))

    def test_admin_lists_orders_but_cannot_create_them(self):
        self.add(self.polo, variant=self.variant(self.polo).pk, quantity=1)
        self.checkout()
        user = get_user_model().objects.create_superuser("admin", "a@example.org", "x" * 16)
        self.client.force_login(user)
        response = self.client.get("/admin/pedidos/")
        self.assertContains(response, Order.objects.get().reference)
        self.assertNotEqual(self.client.get("/admin/pedidos/new/").status_code, 200)
