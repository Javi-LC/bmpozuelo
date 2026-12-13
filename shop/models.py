import secrets
from decimal import Decimal

from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from wagtail.admin.panels import FieldPanel, MultiFieldPanel
from wagtail.contrib.settings.models import BaseSiteSetting, register_setting

POSTAL_CODE = RegexValidator(r"^\d{5}$", "Escribe un código postal de 5 cifras.")


@register_setting(icon="tag")
class ShopSettings(BaseSiteSetting):
    class Meta:
        verbose_name = "Tienda"

    enabled = models.BooleanField(
        "Aceptar pedidos en la web",
        default=True,
        help_text="Desmárcalo para mostrar el catálogo sin permitir compras.",
    )
    local_postal_prefix = models.CharField(
        "Prefijo postal sin envío",
        max_length=2,
        default="13",
        validators=[RegexValidator(r"^\d{2}$", "Usa dos cifras.")],
        help_text="Códigos postales donde solo se ofrece recogida (13 = Ciudad Real).",
    )
    shipping_cost = models.DecimalField(
        "Gastos de envío",
        max_digits=6,
        decimal_places=2,
        default=Decimal("6.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    free_shipping_from = models.DecimalField(
        "Envío gratis a partir de",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Déjalo vacío si el envío nunca es gratuito.",
    )
    pickup_instructions = models.CharField(
        "Instrucciones de recogida",
        max_length=300,
        default="Recoge tu pedido en el pabellón, en horario de entrenamientos. "
        "Te avisaremos por correo cuando esté listo.",
    )
    orders_email = models.EmailField(
        "Correo que recibe los avisos de pedidos",
        blank=True,
        help_text="Si está vacío, se usa el correo público del club.",
    )
    panels = [
        FieldPanel("enabled"),
        MultiFieldPanel(
            [
                FieldPanel("local_postal_prefix"),
                FieldPanel("shipping_cost"),
                FieldPanel("free_shipping_from"),
                FieldPanel("pickup_instructions"),
            ],
            heading="Entrega",
        ),
        FieldPanel("orders_email"),
    ]

    def allows_shipping_to(self, postal_code):
        return bool(postal_code) and not postal_code.startswith(self.local_postal_prefix)

    def shipping_for(self, subtotal):
        if self.free_shipping_from is not None and subtotal >= self.free_shipping_from:
            return Decimal("0.00")
        return self.shipping_cost


def new_reference():
    return "BMP-" + secrets.token_hex(4).upper()


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente de pago"
        PAID = "paid", "Pagado"
        PREPARING = "preparing", "En preparación"
        READY = "ready", "Listo para recoger"
        SHIPPED = "shipped", "Enviado"
        DELIVERED = "delivered", "Entregado"
        CANCELLED = "cancelled", "Cancelado"

    class Delivery(models.TextChoices):
        PICKUP = "pickup", "Recogida en el club"
        SHIPPING = "shipping", "Envío a domicilio"
        EMAIL = "email", "Entrega por correo electrónico"

    reference = models.CharField("Referencia", max_length=16, unique=True, default=new_reference)
    site = models.ForeignKey("wagtailcore.Site", on_delete=models.PROTECT, related_name="+")
    status = models.CharField(
        "Estado", max_length=12, choices=Status.choices, default=Status.PENDING
    )
    delivery = models.CharField("Entrega", max_length=10, choices=Delivery.choices)
    full_name = models.CharField("Nombre y apellidos", max_length=150)
    email = models.EmailField("Correo electrónico")
    phone = models.CharField("Teléfono", max_length=20)
    address = models.CharField("Dirección", max_length=200, blank=True)
    city = models.CharField("Localidad", max_length=100, blank=True)
    postal_code = models.CharField(
        "Código postal", max_length=5, blank=True, validators=[POSTAL_CODE]
    )
    province = models.CharField("Provincia", max_length=60, blank=True)
    is_member = models.BooleanField("Compra con precio de socio", default=False)
    member_number = models.CharField("Número de socio", max_length=30, blank=True)
    customer_notes = models.TextField("Comentarios del cliente", max_length=500, blank=True)
    internal_notes = models.TextField("Notas internas del club", blank=True)
    subtotal = models.DecimalField("Subtotal", max_digits=9, decimal_places=2)
    shipping_cost = models.DecimalField("Envío", max_digits=7, decimal_places=2)
    total = models.DecimalField("Total", max_digits=9, decimal_places=2)
    payment_provider = models.CharField("Pasarela", max_length=30, blank=True)
    payment_reference = models.CharField("Referencia del pago", max_length=80, blank=True)
    paid_at = models.DateTimeField("Pagado el", null=True, blank=True)
    privacy_accepted_at = models.DateTimeField("Aceptación de la privacidad")
    created_at = models.DateTimeField("Creado", auto_now_add=True)
    updated_at = models.DateTimeField("Actualizado", auto_now=True)

    class Meta:
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference} · {self.full_name}"

    @property
    def is_paid(self):
        return self.paid_at is not None


class OrderLine(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(
        "club.ProductPage", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    variant = models.ForeignKey(
        "club.ProductVariant", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    title = models.CharField("Producto", max_length=255)
    kind = models.CharField("Tipo", max_length=10)
    variant_label = models.CharField("Talla", max_length=40, blank=True)
    personalization_name = models.CharField("Nombre a estampar", max_length=12, blank=True)
    personalization_number = models.PositiveSmallIntegerField("Dorsal", null=True, blank=True)
    unit_price = models.DecimalField("Precio unitario", max_digits=8, decimal_places=2)
    quantity = models.PositiveSmallIntegerField("Cantidad")
    line_total = models.DecimalField("Importe", max_digits=9, decimal_places=2)

    class Meta:
        verbose_name = "Línea de pedido"
        verbose_name_plural = "Líneas de pedido"

    def __str__(self):
        return f"{self.quantity} × {self.title}"
