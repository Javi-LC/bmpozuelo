from django.db import models
from wagtail.admin.panels import FieldPanel
from wagtail.contrib.settings.models import BaseSiteSetting, register_setting


@register_setting(icon="form")
class SupportSettings(BaseSiteSetting):
    membership_open = models.BooleanField("Aceptar solicitudes de socio en la web", default=True)
    sponsorship_open = models.BooleanField(
        "Aceptar propuestas de patrocinio en la web", default=True
    )
    notification_email = models.EmailField(
        "Correo que recibe los avisos",
        blank=True,
        help_text="Si está vacío, se usa el correo público del club. "
        "El aviso no incluye datos personales: se consultan en el panel.",
    )
    panels = [
        FieldPanel("membership_open"),
        FieldPanel("sponsorship_open"),
        FieldPanel("notification_email"),
    ]

    class Meta:
        verbose_name = "Formularios de socios y patrocinio"


class SupportRequest(models.Model):
    """Datos mínimos para que el club devuelva el contacto."""

    class Status(models.TextChoices):
        NEW = "new", "Nueva"
        CONTACTED = "contacted", "Contactada"
        CLOSED = "closed", "Cerrada"

    site = models.ForeignKey("wagtailcore.Site", on_delete=models.CASCADE, related_name="+")
    status = models.CharField("Estado", max_length=10, choices=Status.choices, default=Status.NEW)
    full_name = models.CharField("Nombre y apellidos", max_length=150)
    email = models.EmailField("Correo electrónico")
    phone = models.CharField("Teléfono", max_length=20, blank=True)
    message = models.TextField("Mensaje", max_length=1000, blank=True)
    internal_notes = models.TextField("Notas internas del club", blank=True)
    privacy_accepted_at = models.DateTimeField("Lectura de la información de privacidad")
    created_at = models.DateTimeField("Recibida", auto_now_add=True, db_index=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]


class MembershipRequest(SupportRequest):
    class Kind(models.TextChoices):
        JOIN = "join", "Quiero hacerme socio o socia"
        RENEW = "renew", "Quiero renovar"

    kind = models.CharField("Solicitud", max_length=10, choices=Kind.choices, default=Kind.JOIN)

    class Meta(SupportRequest.Meta):
        verbose_name = "Solicitud de socio"
        verbose_name_plural = "Solicitudes de socio"

    def __str__(self):
        return f"Solicitud de socio {self.pk}"


class SponsorshipRequest(SupportRequest):
    class Interest(models.TextChoices):
        ADVICE = "advice", "Quiero que me asesoréis"
        PROTECTOR = "protector", "Empresa socio protectora"
        BANNER = "banner", "Lona, redes y retransmisiones"
        SHIRT = "shirt", "Logo en la camiseta"
        TEAM = "team", "Nombre de un equipo"

    company = models.CharField("Empresa o entidad", max_length=150)
    interest = models.CharField(
        "Me interesa", max_length=12, choices=Interest.choices, default=Interest.ADVICE
    )

    class Meta(SupportRequest.Meta):
        verbose_name = "Propuesta de patrocinio"
        verbose_name_plural = "Propuestas de patrocinio"

    def __str__(self):
        return f"Propuesta de patrocinio {self.pk}"
