from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone
from wagtail.admin.panels import FieldPanel
from wagtail.api import APIField
from wagtail.contrib.settings.models import BaseSiteSetting, register_setting
from wagtail.fields import RichTextField
from wagtail.images.models import AbstractImage, AbstractRendition, Image
from wagtail.models import Page

from .serializers import ApprovedImageField, PublicRichTextField, PublicTeamField

TEXT_FEATURES = ["h2", "h3", "bold", "italic", "ol", "ul", "link"]


@register_setting
class ClubSettings(BaseSiteSetting):
    club_name = models.CharField("Nombre público", max_length=150, default="BM Pozuelo")
    legal_name = models.CharField("Denominación legal", max_length=200, blank=True)
    tax_id = models.CharField("NIF", max_length=20, blank=True)
    address = models.TextField("Domicilio", blank=True)
    registry = models.CharField("Datos registrales", max_length=300, blank=True)
    contact_email = models.EmailField("Correo público", blank=True)
    privacy_email = models.EmailField("Correo para derechos de protección de datos", blank=True)
    panels = [
        FieldPanel(name)
        for name in (
            "club_name",
            "legal_name",
            "tax_id",
            "address",
            "registry",
            "contact_email",
            "privacy_email",
        )
    ]


class PublicImage(AbstractImage):
    """Solo activos aprobados para Internet. Nunca almacenar justificantes personales aquí."""

    credit = models.CharField("Crédito de la imagen", max_length=200)
    rights_reference = models.CharField(
        "Referencia interna de autorización o licencia",
        max_length=200,
        help_text="Código de expediente; no nombres de menores ni documentos de consentimiento.",
    )
    approved_for_publication = models.BooleanField(
        "He verificado los derechos y la legitimación para publicar esta imagen en Internet",
        default=False,
        help_text="Las imágenes subidas pueden generar miniaturas públicas, incluso en borradores.",
    )
    admin_form_fields = Image.admin_form_fields + (
        "credit",
        "rights_reference",
        "approved_for_publication",
    )

    def clean(self):
        super().clean()
        if not self.approved_for_publication and not self.pk:
            raise ValidationError(
                {"approved_for_publication": "Verifica la autorización antes de subir el archivo."}
            )


class PublicRendition(AbstractRendition):
    image = models.ForeignKey(PublicImage, on_delete=models.CASCADE, related_name="renditions")

    class Meta:
        unique_together = (("image", "filter_spec", "focal_point_key"),)


class HomePage(Page):
    introduction = models.TextField("Introducción", blank=True)
    template = "club/home_page.html"
    max_count = 1
    parent_page_types = ["wagtailcore.Page"]
    subpage_types = ["club.InfoPage", "club.LegalPage", "club.SectionPage"]
    content_panels = Page.content_panels + [FieldPanel("introduction")]
    api_fields = [APIField("introduction")]

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        context["children"] = self.get_children().live().public().specific()
        return context


class InfoPage(Page):
    body = RichTextField("Contenido", features=TEXT_FEATURES, blank=True)
    template = "club/info_page.html"
    parent_page_types = ["club.HomePage"]
    subpage_types = []
    content_panels = Page.content_panels + [FieldPanel("body")]
    api_fields = [APIField("body", serializer=PublicRichTextField())]


class LegalPage(InfoPage):
    class Kind(models.TextChoices):
        NOTICE = "notice", "Aviso legal"
        PRIVACY = "privacy", "Privacidad"
        COOKIES = "cookies", "Cookies"
        ACCESSIBILITY = "accessibility", "Accesibilidad"

    kind = models.CharField("Tipo", max_length=20, choices=Kind.choices)
    version = models.CharField("Versión del texto", max_length=30, blank=True)
    reviewed_on = models.DateField("Fecha de revisión por el responsable", null=True, blank=True)
    content_panels = InfoPage.content_panels + [
        FieldPanel("kind"),
        FieldPanel("version"),
        FieldPanel("reviewed_on"),
    ]
    api_fields = InfoPage.api_fields + [
        APIField("kind"),
        APIField("version"),
        APIField("reviewed_on"),
    ]


class SectionPage(Page):
    class Section(models.TextChoices):
        NEWS = "news", "Noticias"
        TEAMS = "teams", "Equipos"
        MATCHES = "matches", "Partidos"
        SPONSORS = "sponsors", "Patrocinadores"

    section = models.CharField("Sección", max_length=20, choices=Section.choices)
    introduction = models.TextField("Introducción", blank=True)
    template = "club/section_page.html"
    parent_page_types = ["club.HomePage"]
    subpage_types = ["club.NewsPage", "club.TeamPage", "club.MatchPage", "club.SponsorPage"]
    content_panels = Page.content_panels + [FieldPanel("section"), FieldPanel("introduction")]
    api_fields = [APIField("section"), APIField("introduction")]

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        context["children"] = self.get_children().live().public().specific()
        return context


class EditorialPage(Page):
    """Campos comunes, estables e independientes del diseño del frontend."""

    summary = models.TextField("Resumen", blank=True)
    body = RichTextField("Contenido", features=TEXT_FEATURES, blank=True)
    image = models.ForeignKey(
        "club.PublicImage",
        verbose_name="Imagen pública aprobada",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    image_alt = models.CharField("Texto alternativo", max_length=250, blank=True)
    template = "club/editorial_page.html"
    parent_page_types = ["club.SectionPage"]
    subpage_types = []
    section_name = ""
    api_fields = [
        APIField("summary"),
        APIField("body", serializer=PublicRichTextField()),
        APIField("image", serializer=ApprovedImageField()),
        APIField("image_alt"),
    ]
    content_panels = Page.content_panels + [
        FieldPanel("summary"),
        FieldPanel("body"),
        FieldPanel("image"),
        FieldPanel("image_alt"),
    ]

    def clean(self):
        super().clean()
        if self.image_id and not self.image_alt.strip():
            raise ValidationError({"image_alt": "Añade un texto alternativo para esta imagen."})
        if self.image_id and not self.image.approved_for_publication:
            raise ValidationError({"image": "Esta imagen no está aprobada para publicación."})
        if self.get_parent():
            parent = self.get_parent().specific
            if isinstance(parent, SectionPage) and parent.section != self.section_name:
                raise ValidationError("Este contenido no corresponde a la sección seleccionada.")

    class Meta:
        abstract = True


class NewsPage(EditorialPage):
    published_date = models.DateField("Fecha de la noticia", default=timezone.localdate)
    section_name = SectionPage.Section.NEWS
    api_fields = EditorialPage.api_fields + [APIField("published_date")]
    content_panels = EditorialPage.content_panels + [FieldPanel("published_date")]


class TeamPage(EditorialPage):
    category = models.CharField("Categoría", max_length=100)
    season = models.CharField(
        "Temporada",
        max_length=9,
        validators=[RegexValidator(r"^\d{4}/\d{4}$", "Usa el formato 2026/2027.")],
    )
    section_name = SectionPage.Section.TEAMS
    api_fields = EditorialPage.api_fields + [APIField("category"), APIField("season")]
    content_panels = EditorialPage.content_panels + [FieldPanel("category"), FieldPanel("season")]

    def clean(self):
        super().clean()
        if len(self.season) == 9 and self.season[:4].isdigit() and self.season[5:].isdigit():
            if int(self.season[5:]) != int(self.season[:4]) + 1:
                raise ValidationError(
                    {"season": "La temporada debe abarcar dos años consecutivos."}
                )


class MatchPage(EditorialPage):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Programado"
        PLAYED = "played", "Finalizado"
        POSTPONED = "postponed", "Aplazado"
        CANCELLED = "cancelled", "Cancelado"

    team = models.ForeignKey("club.TeamPage", on_delete=models.PROTECT, related_name="matches")
    opponent = models.CharField("Rival", max_length=150)
    competition = models.CharField("Competición", max_length=150, blank=True)
    starts_at = models.DateTimeField("Fecha y hora")
    venue = models.CharField("Instalación", max_length=200)
    home_game = models.BooleanField("El club juega como local", default=True)
    status = models.CharField(
        "Estado", max_length=20, choices=Status.choices, default=Status.SCHEDULED
    )
    club_score = models.PositiveSmallIntegerField("Goles del club", null=True, blank=True)
    opponent_score = models.PositiveSmallIntegerField("Goles del rival", null=True, blank=True)
    section_name = SectionPage.Section.MATCHES
    api_fields = EditorialPage.api_fields + [
        APIField("team", serializer=PublicTeamField()),
        *[
            APIField(name)
            for name in (
                "opponent",
                "competition",
                "starts_at",
                "venue",
                "home_game",
                "status",
                "club_score",
                "opponent_score",
            )
        ],
    ]
    content_panels = EditorialPage.content_panels + [
        FieldPanel(name)
        for name in (
            "team",
            "opponent",
            "competition",
            "starts_at",
            "venue",
            "home_game",
            "status",
            "club_score",
            "opponent_score",
        )
    ]

    def clean(self):
        super().clean()
        if self.status == self.Status.PLAYED:
            if self.club_score is None or self.opponent_score is None:
                raise ValidationError("Un partido finalizado debe tener ambos resultados.")
        elif self.club_score is not None or self.opponent_score is not None:
            raise ValidationError("Solo los partidos finalizados pueden tener resultados.")

    class Meta:
        constraints = [
            models.CheckConstraint(
                name="match_scores_follow_status",
                condition=(
                    models.Q(
                        status="played", club_score__isnull=False, opponent_score__isnull=False
                    )
                    | (
                        ~models.Q(status="played")
                        & models.Q(club_score__isnull=True, opponent_score__isnull=True)
                    )
                ),
            )
        ]


class SponsorPage(EditorialPage):
    website = models.URLField("Web del patrocinador", blank=True)
    section_name = SectionPage.Section.SPONSORS
    api_fields = EditorialPage.api_fields + [APIField("website")]
    content_panels = EditorialPage.content_panels + [FieldPanel("website")]
