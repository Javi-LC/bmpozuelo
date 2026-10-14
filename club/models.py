from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone
from modelcluster.fields import ParentalKey
from wagtail.admin.panels import FieldPanel, InlinePanel
from wagtail.api import APIField
from wagtail.contrib.settings.models import BaseSiteSetting, register_setting
from wagtail.fields import RichTextField
from wagtail.images.models import AbstractImage, AbstractRendition, Image
from wagtail.models import Orderable, Page

from .serializers import (
    ApprovedImageField,
    PublicRichTextField,
    PublicRosterField,
    PublicStaffField,
    PublicTeamField,
)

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
    venue = models.CharField("Pabellón", max_length=200, blank=True)
    instagram_url = models.URLField("Instagram", blank=True)
    twitter_url = models.URLField("X", blank=True)
    youtube_url = models.URLField("YouTube", blank=True)
    crest = models.ForeignKey(
        "club.PublicImage",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name="Escudo público del club",
    )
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
            "venue",
            "instagram_url",
            "twitter_url",
            "youtube_url",
            "crest",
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
    headline = models.CharField("Titular principal", max_length=150, blank=True)
    season_label = models.CharField("Temporada y competición", max_length=150, blank=True)
    hero_image = models.ForeignKey(
        "club.PublicImage",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name="Imagen de portada",
    )
    template = "club/home_page.html"
    max_count = 1
    parent_page_types = ["wagtailcore.Page"]
    subpage_types = ["club.InfoPage", "club.LegalPage", "club.SectionPage"]
    content_panels = Page.content_panels + [
        FieldPanel("introduction"),
        FieldPanel("headline"),
        FieldPanel("season_label"),
        FieldPanel("hero_image"),
        InlinePanel("milestones", label="Historia del club"),
    ]
    api_fields = [
        APIField("introduction"),
        APIField("headline"),
        APIField("season_label"),
        APIField("hero_image", serializer=ApprovedImageField()),
    ]

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        context["children"] = self.get_children().live().public().specific()
        from .presentation import homepage_context

        context.update(homepage_context(request))
        return context


class InfoPage(Page):
    class Purpose(models.TextChoices):
        INFORMATION = "information", "Información general"
        CLUB = "club", "Historia y junta directiva"
        MEMBERSHIP = "membership", "Escuela e inscripción"
        SHOP = "shop", "Información de tienda"

    body = RichTextField("Contenido", features=TEXT_FEATURES, blank=True)
    purpose = models.CharField(
        "Uso del contenido",
        max_length=20,
        choices=Purpose.choices,
        default=Purpose.INFORMATION,
    )
    template = "club/info_page.html"
    parent_page_types = ["club.HomePage"]
    subpage_types = []
    content_panels = Page.content_panels + [
        FieldPanel("body"),
        FieldPanel("purpose"),
        InlinePanel("board_members", label="Junta directiva"),
    ]
    api_fields = [APIField("body", serializer=PublicRichTextField())]

    def get_template(self, request, *args, **kwargs):
        return {
            self.Purpose.CLUB: "club/club_page.html",
            self.Purpose.MEMBERSHIP: "club/membership_page.html",
            self.Purpose.SHOP: "club/shop_page.html",
        }.get(self.purpose, self.template)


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
        from .presentation import section_context

        context.update(section_context(self, request))
        return context

    def get_template(self, request, *args, **kwargs):
        return {
            self.Section.TEAMS: "club/teams_page.html",
            self.Section.MATCHES: "club/matches_page.html",
            self.Section.NEWS: "club/news_index.html",
            self.Section.SPONSORS: "club/sponsors_page.html",
        }.get(self.section, self.template)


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
    class Category(models.TextChoices):
        FIRST_TEAM = "first_team", "Primer equipo"
        ACADEMY = "academy", "Cantera"
        CLUB = "club", "Club"

    category = models.CharField(
        "Categoría", max_length=20, choices=Category.choices, default="club"
    )
    published_date = models.DateField("Fecha de la noticia", default=timezone.localdate)
    section_name = SectionPage.Section.NEWS
    api_fields = EditorialPage.api_fields + [APIField("published_date"), APIField("category")]
    content_panels = EditorialPage.content_panels + [
        FieldPanel("published_date"),
        FieldPanel("category"),
    ]
    template = "club/news_page.html"


class TeamPage(EditorialPage):
    competition = models.CharField("Competición", max_length=150, blank=True)
    sponsor_name = models.CharField("Denominación de patrocinio", max_length=150, blank=True)
    category = models.CharField("Categoría", max_length=100)
    season = models.CharField(
        "Temporada",
        max_length=9,
        validators=[RegexValidator(r"^\d{4}/\d{4}$", "Usa el formato 2026/2027.")],
    )
    section_name = SectionPage.Section.TEAMS
    api_fields = EditorialPage.api_fields + [
        APIField("category"),
        APIField("season"),
        APIField("competition"),
        APIField("sponsor_name"),
        APIField("roster", serializer=PublicRosterField()),
        APIField("staff", serializer=PublicStaffField()),
    ]
    content_panels = EditorialPage.content_panels + [
        FieldPanel("category"),
        FieldPanel("season"),
        FieldPanel("competition"),
        FieldPanel("sponsor_name"),
        InlinePanel("roster", label="Plantilla pública"),
        InlinePanel("staff", label="Cuerpo técnico"),
    ]
    template = "club/team_page.html"

    @property
    def public_roster(self):
        return self.roster.filter(is_public=True).select_related("portrait")

    @property
    def public_staff(self):
        return self.staff.filter(is_public=True)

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
    time_confirmed = models.BooleanField("Horario confirmado", default=False)
    round_number = models.PositiveSmallIntegerField("Jornada", null=True, blank=True)
    source_label = models.CharField("Fuente del calendario", max_length=200, blank=True)
    opponent_badge = models.ForeignKey(
        "club.PublicImage",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name="Escudo del rival",
    )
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
        APIField("opponent_badge", serializer=ApprovedImageField()),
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
                "time_confirmed",
                "round_number",
                "source_label",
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
            "time_confirmed",
            "round_number",
            "source_label",
            "opponent_badge",
        )
    ]
    template = "club/match_page.html"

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


class StoryMilestone(Orderable):
    page = ParentalKey(HomePage, on_delete=models.CASCADE, related_name="milestones")
    year = models.PositiveSmallIntegerField("Año")
    description = models.CharField("Hito", max_length=300)
    panels = [FieldPanel("year"), FieldPanel("description")]


class BoardMember(Orderable):
    page = ParentalKey(InfoPage, on_delete=models.CASCADE, related_name="board_members")
    role = models.CharField("Cargo", max_length=100)
    name = models.CharField("Nombre público", max_length=200)
    panels = [FieldPanel("role"), FieldPanel("name")]


class PublicRosterMember(Orderable):
    page = ParentalKey(TeamPage, on_delete=models.CASCADE, related_name="roster")
    name = models.CharField("Nombre público", max_length=150)
    number = models.PositiveSmallIntegerField("Dorsal", null=True, blank=True)
    position = models.CharField("Posición confirmada", max_length=100, blank=True)
    portrait = models.ForeignKey(
        PublicImage,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name="Fotografía pública aprobada",
    )
    is_public = models.BooleanField("Mostrar en la plantilla pública", default=False)
    panels = [FieldPanel(name) for name in ("name", "number", "position", "portrait", "is_public")]


class PublicTeamStaff(Orderable):
    page = ParentalKey(TeamPage, on_delete=models.CASCADE, related_name="staff")
    role = models.CharField("Cargo", max_length=100)
    name = models.CharField("Nombre público", max_length=150)
    is_public = models.BooleanField("Mostrar en el cuerpo técnico", default=False)
    panels = [FieldPanel("role"), FieldPanel("name"), FieldPanel("is_public")]
