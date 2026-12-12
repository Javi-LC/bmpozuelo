from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.http import Http404
from django.utils import timezone
from modelcluster.fields import ParentalKey
from wagtail.admin.panels import FieldPanel, InlinePanel
from wagtail.api import APIField
from wagtail.contrib.settings.models import BaseSiteSetting, register_setting
from wagtail.fields import RichTextField, StreamField
from wagtail.images.models import AbstractImage, AbstractRendition, Image
from wagtail.models import Orderable, Page

from .homepage import (
    STANDARD_SECTIONS,
    TEXT_FEATURES,
    HomepageSections,
    InstagramPostBlock,
    default_homepage_sections,
)
from .serializers import (
    ApprovedImageField,
    PublicRichTextField,
    PublicRosterField,
    PublicStaffField,
    PublicTeamField,
)

SHOP_INTRO_PLACEHOLDER = (
    "<h2>La tienda está en preparación</h2>"
    "<p>Este espacio reunirá la equipación y el merchandising del club "
    "cuando se confirme el catálogo, los precios y la disponibilidad.</p>"
    "<p>Por ahora no se realizan compras, reservas ni pagos a través de esta web.</p>"
)


@register_setting
class ClubSettings(BaseSiteSetting):
    class Meta:
        verbose_name = "Datos del club"

    club_name = models.CharField("Nombre público", max_length=150, default="BM Pozuelo")
    legal_name = models.CharField("Denominación legal", max_length=200, blank=True)
    tax_id = models.CharField("NIF", max_length=20, blank=True)
    address = models.TextField("Domicilio", blank=True)
    registry = models.CharField("Datos registrales", max_length=300, blank=True)
    contact_email = models.EmailField("Correo público", blank=True)
    privacy_email = models.EmailField("Correo para derechos de protección de datos", blank=True)
    venue = models.CharField("Pabellón", max_length=200, blank=True)
    instagram_url = models.URLField("Instagram", blank=True)
    instagram_posts = StreamField(
        [("post", InstagramPostBlock())],
        verbose_name="Selección manual de Instagram",
        blank=True,
        help_text="Se muestra mientras no haya publicaciones sincronizadas.",
    )
    instagram_sync_reference = models.CharField(
        "Referencia de autorización para sincronizar Instagram",
        max_length=120,
        blank=True,
        help_text="Referencia interna de la autorización para republicar la cuenta en la web.",
    )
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
            "instagram_posts",
            "instagram_sync_reference",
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


class InstagramFeedPost(models.Model):
    site = models.ForeignKey("wagtailcore.Site", on_delete=models.CASCADE)
    profile = models.CharField(max_length=30)
    remote_id = models.CharField(max_length=40)
    url = models.URLField()
    published_at = models.DateTimeField()
    image = models.ForeignKey(PublicImage, blank=True, null=True, on_delete=models.SET_NULL)
    seen_at = models.DateTimeField()
    is_listed = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("site", "remote_id"), name="unique_instagram_post")
        ]
        indexes = [models.Index(fields=("site", "profile", "is_listed", "-published_at"))]

    @property
    def published_on(self):
        return self.published_at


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
    homepage_sections = StreamField(
        HomepageSections(block_counts={name: {"max_num": 1} for name in STANDARD_SECTIONS}),
        verbose_name="Bloques de la portada",
        help_text="Usa los controles de cada bloque para moverlo o quitarlo. Añade «Texto libre» "
        "para crear un aviso. El titular principal se muestra siempre arriba.",
        blank=True,
        default=default_homepage_sections,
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
        FieldPanel("homepage_sections"),
        InlinePanel("milestones", label="Historia del club"),
    ]
    api_fields = [
        APIField("introduction"),
        APIField("headline"),
        APIField("season_label"),
        APIField("hero_image", serializer=ApprovedImageField()),
    ]

    class Meta:
        verbose_name = "Portada"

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
    subpage_types = ["club.ProductPage"]
    content_panels = Page.content_panels + [
        FieldPanel("body"),
        FieldPanel("purpose"),
        InlinePanel("board_members", label="Junta directiva"),
    ]
    api_fields = [APIField("body", serializer=PublicRichTextField())]

    class Meta:
        verbose_name = "Página informativa"

    def clean(self):
        super().clean()
        if (
            self.pk
            and self.purpose != self.Purpose.SHOP
            and ProductPage.objects.child_of(self).exists()
        ):
            raise ValidationError(
                {"purpose": "Mueve o elimina los productos antes de cambiar el uso."}
            )

    def route(self, request, path_components):
        if path_components and not self.live:
            raise Http404
        return super().route(request, path_components)

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        if self.purpose == self.Purpose.SHOP:
            from .presentation import visible

            products = list(
                visible(ProductPage, request)
                .child_of(self)
                .select_related("image")
                .order_by("path")
            )
            context["products"] = products
            context["shop_intro"] = (
                "" if self.body == SHOP_INTRO_PLACEHOLDER and products else self.body
            )
        return context

    def get_template(self, request, *args, **kwargs):
        return {
            self.Purpose.CLUB: "club/club_page.html",
            self.Purpose.MEMBERSHIP: "club/membership_page.html",
            self.Purpose.SHOP: "club/shop_page.html",
        }.get(self.purpose, self.template)


class LegalPage(InfoPage):
    subpage_types = []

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

    class Meta:
        verbose_name = "Página legal"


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

    class Meta:
        verbose_name = "Sección"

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

    @classmethod
    def can_exist_under(cls, parent):
        parent = parent.specific
        return super().can_exist_under(parent) and (
            not isinstance(parent, SectionPage) or parent.section == cls.section_name
        )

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
    display_order = models.PositiveSmallIntegerField(
        "Prioridad de aparición",
        validators=[MinValueValidator(1)],
        null=True,
        blank=True,
        help_text="El 1 aparece primero. Deja el campo vacío para ordenar por fecha reciente.",
    )
    section_name = SectionPage.Section.NEWS
    api_fields = EditorialPage.api_fields + [APIField("published_date"), APIField("category")]
    content_panels = EditorialPage.content_panels + [
        FieldPanel("published_date"),
        FieldPanel("category"),
        FieldPanel("display_order"),
    ]
    template = "club/news_page.html"

    class Meta:
        verbose_name = "Noticia"
        verbose_name_plural = "Noticias"


class ProductPage(EditorialPage):
    price = models.DecimalField(
        "Precio en euros",
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        null=True,
        blank=True,
        help_text="Déjalo vacío si prefieres que el público consulte el precio al club.",
    )
    availability = models.CharField(
        "Disponibilidad, tallas o variantes", max_length=200, blank=True
    )
    parent_page_types = ["club.InfoPage"]
    template = "club/product_page.html"
    content_panels = EditorialPage.content_panels + [
        FieldPanel("price"),
        FieldPanel("availability"),
    ]
    api_fields = EditorialPage.api_fields + [APIField("price"), APIField("availability")]

    @classmethod
    def can_exist_under(cls, parent):
        parent = parent.specific
        return super().can_exist_under(parent) and parent.purpose == InfoPage.Purpose.SHOP

    def clean(self):
        super().clean()
        parent = self.get_parent()
        if parent and not self.can_exist_under(parent):
            raise ValidationError("Los productos solo se pueden colocar en la tienda.")

    class Meta:
        verbose_name = "Producto"
        verbose_name_plural = "Productos"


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

    class Meta:
        verbose_name = "Equipo"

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
        verbose_name = "Partido"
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

    class Meta:
        verbose_name = "Patrocinador"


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
