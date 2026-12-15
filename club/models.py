from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.http import Http404
from django.template.response import TemplateResponse
from django.utils import timezone
from modelcluster.fields import ParentalKey
from wagtail.admin.panels import FieldPanel, InlinePanel, MultiFieldPanel
from wagtail.api import APIField
from wagtail.contrib.routable_page.models import RoutablePageMixin, path
from wagtail.contrib.settings.models import BaseSiteSetting, register_setting
from wagtail.contrib.table_block.blocks import TableBlock
from wagtail.fields import RichTextField, StreamField
from wagtail.images.models import AbstractImage, AbstractRendition, Image
from wagtail.models import Orderable, Page
from wagtail.snippets.models import register_snippet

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
    contact_phone = models.CharField("Teléfono público", max_length=30, blank=True)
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
    facebook_url = models.URLField("Facebook", blank=True)
    youtube_url = models.URLField("YouTube", blank=True)
    results_embed_url = models.URLField(
        "Enlace de resultados oficiales (iSquad)",
        blank=True,
        max_length=600,
        validators=[
            RegexValidator(
                r"\Ahttps://resultadosbalonmano\.isquad\.es/[^\s]*\Z",
                "Pega el enlace «Insertar en otra web» de resultadosbalonmano.isquad.es.",
            )
        ],
        help_text="En iSquad: competición › Más › Insertar en otra web › copiar enlace. "
        "La web solo lo carga cuando el visitante pulsa el botón.",
    )
    membership_url = models.URLField(
        "Enlace para hacerse socio (Cluber)",
        blank=True,
        help_text="Con un enlace, la cabecera muestra el botón «Hazte socio».",
    )
    tickets_url = models.URLField(
        "Enlace de venta de entradas (Cluber)",
        blank=True,
        help_text="Con un enlace, la cabecera y los partidos en casa muestran «Entradas».",
    )
    crest = models.ForeignKey(
        "club.PublicImage",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name="Escudo público del club",
    )
    panels = [
        MultiFieldPanel(
            [FieldPanel(name) for name in ("club_name", "crest", "venue")],
            heading="Identidad",
        ),
        MultiFieldPanel(
            [FieldPanel(name) for name in ("contact_email", "contact_phone", "privacy_email")],
            heading="Contacto",
        ),
        MultiFieldPanel(
            [
                FieldPanel("membership_url"),
                FieldPanel("tickets_url"),
                FieldPanel("results_embed_url"),
            ],
            heading="Socios, entradas y resultados",
        ),
        MultiFieldPanel(
            [
                FieldPanel(name)
                for name in (
                    "instagram_url",
                    "facebook_url",
                    "twitter_url",
                    "youtube_url",
                    "instagram_posts",
                    "instagram_sync_reference",
                )
            ],
            heading="Redes sociales",
        ),
        MultiFieldPanel(
            [FieldPanel(name) for name in ("legal_name", "tax_id", "address", "registry")],
            heading="Datos legales",
        ),
    ]

    def save(self, *args, **kwargs):
        # Al pegar el enlace de una publicación sin foto, se descarga su imagen original.
        from .instagram import attach_previews

        attach_previews(self)
        super().save(*args, **kwargs)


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

        sections = list(self.homepage_sections)
        if [section.block_type for section in sections[:2]] == ["matchday", "news"]:
            sections[0], sections[1] = sections[1], sections[0]
        context["front_sections"] = sections
        context["front_has_news"] = any(section.block_type == "news" for section in sections)
        context["front_history"] = self.milestones.select_related("image").order_by(
            "year",
            models.Case(models.When(image__approved_for_publication=True, then=0), default=1),
            "-highlight",
            "sort_order",
            "pk",
        )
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
    tagline = models.CharField(
        "Lema", max_length=120, blank=True, help_text="Frase destacada en la cabecera."
    )
    hero_image = models.ForeignKey(
        "club.PublicImage",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name="Imagen de cabecera",
    )
    template = "club/info_page.html"
    parent_page_types = ["club.HomePage"]
    subpage_types = ["club.ProductPage"]
    content_panels = Page.content_panels + [
        FieldPanel("tagline"),
        FieldPanel("hero_image"),
        FieldPanel("body"),
        FieldPanel("purpose"),
        InlinePanel("features", label="Más allá de la pista"),
        InlinePanel("figures", label="El club en cifras", max_num=6),
        InlinePanel("honours", label="Palmarés y distinciones"),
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
        if self.purpose == self.Purpose.CLUB:
            honours = list(self.honours.select_related("image"))
            labels = {
                ClubHonour.Kind.TITLE: "Títulos de España",
                ClubHonour.Kind.PODIUM: "Podios nacionales",
                ClubHonour.Kind.PROMOTION: "Ascensos",
                ClubHonour.Kind.AWARD: "Distinciones",
            }
            from .presentation import featured_roster, visible

            context["honours"] = honours
            context["featured_roster"] = featured_roster(request)
            context["featured_team"] = (
                visible(TeamPage, request).filter(slug="primer-equipo-femenino").first()
            )
            context["honour_summary"] = [
                (kind, label, sum(1 for honour in honours if honour.kind == kind))
                for kind, label in labels.items()
                if any(honour.kind == kind for honour in honours)
            ]
        if self.purpose == self.Purpose.MEMBERSHIP:
            from .presentation import visible

            context["base_teams"] = (
                visible(TeamPage, request)
                .filter(group__in=[TeamPage.Group.YOUTH, TeamPage.Group.SCHOOL])
                .order_by("path")
            )
        if self.purpose == self.Purpose.SHOP:
            from .presentation import visible

            catalog = list(
                visible(ProductPage, request)
                .child_of(self)
                .select_related("image", "size_guide")
                .order_by("path")
            )
            category = request.GET.get("categoria", "")
            if category not in ProductPage.Category.values:
                category = ""
            present = {product.category for product in catalog}
            context["products"] = [p for p in catalog if not category or p.category == category]
            context["selected_category"] = category
            context["product_categories"] = [
                (value, label) for value, label in ProductPage.Category.choices if value in present
            ]
            context["size_guides"] = list(
                {p.size_guide_id: p.size_guide for p in catalog if p.size_guide}.values()
            )
            context["shop_intro"] = (
                "" if self.body == SHOP_INTRO_PLACEHOLDER and catalog else self.body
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

    def get_template(self, request, *args, **kwargs):
        return "club/legal_page.html"


class SectionPage(Page):
    class Section(models.TextChoices):
        NEWS = "news", "Noticias"
        TEAMS = "teams", "Equipos"
        MATCHES = "matches", "Partidos"
        SPONSORS = "sponsors", "Patrocinadores"

    section = models.CharField("Sección", max_length=20, choices=Section.choices)
    introduction = models.TextField("Introducción", blank=True)
    body = RichTextField("Contenido adicional", features=TEXT_FEATURES, blank=True)
    template = "club/section_page.html"
    parent_page_types = ["club.HomePage"]
    subpage_types = ["club.NewsPage", "club.TeamPage", "club.MatchPage", "club.SponsorPage"]
    content_panels = Page.content_panels + [
        FieldPanel("section"),
        FieldPanel("introduction"),
        FieldPanel("body"),
    ]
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
        COMPETITION = "competition", "Competición"
        EVENTS = "events", "Eventos"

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


@register_snippet
class SizeGuide(models.Model):
    name = models.CharField("Nombre", max_length=100)
    table = StreamField(
        [("table", TableBlock(label="Tabla de medidas"))],
        verbose_name="Tablas de medidas",
        blank=True,
        help_text="La primera fila es la cabecera. Puedes añadir varias tablas.",
    )
    note = models.CharField(
        "Nota",
        max_length=250,
        blank=True,
        default="Las medidas pueden variar ±2 cm por la confección. Compara con una prenda "
        "que te quede bien, extendida sobre una superficie plana.",
    )
    panels = [FieldPanel("name"), FieldPanel("table"), FieldPanel("note")]

    class Meta:
        verbose_name = "Guía de tallas"
        verbose_name_plural = "Guías de tallas"

    def __str__(self):
        return self.name


class ProductPage(EditorialPage):
    class Kind(models.TextChoices):
        PHYSICAL = "physical", "Prenda o artículo físico"
        DIGITAL = "digital", "Producto digital (se entrega por correo)"
        DONATION = "donation", "Donación con importe libre"

    class Category(models.TextChoices):
        MATCH = "match", "Equipaciones de juego"
        TRAINING = "training", "Entrenamiento"
        LIFESTYLE = "lifestyle", "Paseo y afición"
        SUPPORT = "support", "Apoya al club"

    kind = models.CharField(
        "Tipo de producto", max_length=10, choices=Kind.choices, default=Kind.PHYSICAL
    )
    category = models.CharField(
        "Categoría", max_length=10, choices=Category.choices, default=Category.LIFESTYLE
    )
    member_price = models.DecimalField(
        "Precio para socios",
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        null=True,
        blank=True,
    )
    personalization_price = models.DecimalField(
        "Suplemento por nombre y dorsal",
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        null=True,
        blank=True,
        help_text="Déjalo vacío si el producto no se puede personalizar.",
    )
    minimum_amount = models.DecimalField(
        "Importe mínimo de la donación",
        max_digits=8,
        decimal_places=2,
        default=Decimal("5.00"),
        validators=[MinValueValidator(Decimal("1.00"))],
    )
    size_guide = models.ForeignKey(
        SizeGuide,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name="Guía de tallas",
    )
    for_sale = models.BooleanField(
        "Disponible para comprar en la web",
        default=True,
        help_text="Desmárcalo para mostrar el producto sin botón de compra.",
    )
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
        MultiFieldPanel(
            [FieldPanel("kind"), FieldPanel("category"), FieldPanel("for_sale")],
            heading="Tipo y venta",
        ),
        MultiFieldPanel(
            [
                FieldPanel("price"),
                FieldPanel("member_price"),
                FieldPanel("personalization_price"),
                FieldPanel("minimum_amount"),
            ],
            heading="Precios",
        ),
        FieldPanel("size_guide"),
        InlinePanel("variants", label="Tallas y stock"),
        InlinePanel("gallery", label="Más fotos"),
        FieldPanel("availability"),
    ]
    api_fields = EditorialPage.api_fields + [
        APIField("price"),
        APIField("member_price"),
        APIField("availability"),
        APIField("kind"),
        APIField("category"),
    ]

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        from shop.forms import AddToCartForm

        context.setdefault(
            "cart_form",
            AddToCartForm(self) if settings.SHOP_DEMO_ORDERS and self.purchasable else None,
        )
        from .presentation import visible

        siblings = list(
            visible(ProductPage, request)
            .sibling_of(self, inclusive=False)
            .select_related("image")
            .order_by("path")
        )
        siblings.sort(key=lambda product: product.category != self.category)
        context["siblings"] = siblings[:4]
        return context

    def serve(self, request, *args, **kwargs):
        if request.method != "POST":
            return super().serve(request, *args, **kwargs)
        from django.contrib import messages
        from django.shortcuts import redirect

        from shop.cart import Cart
        from shop.forms import AddToCartForm

        if not settings.SHOP_DEMO_ORDERS or not self.purchasable:
            raise Http404
        form = AddToCartForm(self, request.POST)
        if form.is_valid():
            data = form.cleaned_data
            added = Cart(request).add(
                self,
                variant=form.selected_variant(),
                quantity=data.get("quantity") or 1,
                name=data.get("personalization_name", ""),
                number=data.get("personalization_number"),
                amount=data.get("amount"),
            )
            if added:
                messages.success(request, f"«{self.title}» añadido al carrito.")
                return redirect("shop:cart")
            form.add_error(None, "Tu carrito ya tiene demasiados productos distintos.")
        context = self.get_context(request, *args, **kwargs)
        context["cart_form"] = form
        return TemplateResponse(request, self.get_template(request), context, status=400)

    @property
    def available_variants(self):
        return [variant for variant in self.variants.all() if variant.in_stock]

    @property
    def purchasable(self):
        if not self.for_sale:
            return False
        if self.kind == self.Kind.DONATION:
            return True
        if self.price is None:
            return False
        return not self.variants.exists() or bool(self.available_variants)

    def unit_price(self, member=False):
        if self.kind == self.Kind.DONATION:
            return None
        if member and self.member_price is not None:
            return self.member_price
        return self.price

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


class ProductVariant(Orderable):
    page = ParentalKey(ProductPage, on_delete=models.CASCADE, related_name="variants")
    label = models.CharField("Talla o variante", max_length=40)
    stock = models.PositiveIntegerField(
        "Unidades disponibles",
        null=True,
        blank=True,
        help_text="Déjalo vacío para no controlar el stock (se fabrica bajo pedido).",
    )
    panels = [FieldPanel("label"), FieldPanel("stock")]

    @property
    def in_stock(self):
        return self.stock is None or self.stock > 0

    def __str__(self):
        return self.label


class ProductImage(Orderable):
    page = ParentalKey(ProductPage, on_delete=models.CASCADE, related_name="gallery")
    image = models.ForeignKey(
        PublicImage, on_delete=models.CASCADE, related_name="+", verbose_name="Imagen aprobada"
    )
    alt = models.CharField("Texto alternativo", max_length=200)
    panels = [FieldPanel("image"), FieldPanel("alt")]


GOALKEEPER_POSITIONS = ("portera", "portero", "portería")
POSITION_GROUPS = (
    ("porter", "Porteras"),
    ("central", "Centrales"),
    ("lateral", "Laterales"),
    ("extremo", "Extremos"),
    ("pivote", "Pivotes"),
)


class TeamPage(RoutablePageMixin, EditorialPage):
    class Group(models.TextChoices):
        SENIOR = "senior", "Primeros equipos"
        YOUTH = "youth", "Formación"
        SCHOOL = "school", "Escuela"

    group = models.CharField("Bloque", max_length=10, choices=Group.choices, default=Group.SENIOR)
    featured = models.BooleanField(
        "Destacar en la portada",
        default=False,
        help_text="La portada muestra solo los equipos destacados.",
    )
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
        APIField("roster", serializer=PublicRosterField(source="public_roster")),
        APIField("staff", serializer=PublicStaffField()),
    ]
    content_panels = EditorialPage.content_panels + [
        FieldPanel("category"),
        FieldPanel("season"),
        FieldPanel("group"),
        FieldPanel("featured"),
        FieldPanel("competition"),
        FieldPanel("sponsor_name"),
        InlinePanel("roster", label="Plantilla pública"),
        InlinePanel("staff", label="Cuerpo técnico"),
    ]
    template = "club/team_page.html"

    class Meta:
        verbose_name = "Equipo"

    @path("jugadora/<int:member_id>/", name="player")
    def player(self, request, member_id):
        member = self.public_roster.filter(pk=member_id).first()
        if member is None:
            raise Http404
        return self.render(
            request, context_overrides={"player": member}, template="club/player_page.html"
        )

    @property
    def public_roster(self):
        roster = self.roster.filter(is_public=True).select_related("portrait")
        if self.group != self.Group.SENIOR:
            return roster.none()
        today = timezone.localdate()
        day = 28 if (today.month, today.day) == (2, 29) else today.day
        adult_cutoff = today.replace(year=today.year - 18, day=day)
        return roster.filter(
            models.Q(birth_date__isnull=True) | models.Q(birth_date__lte=adult_cutoff)
        )

    @property
    def photo_credits(self):
        return sorted(
            {
                member.portrait.credit
                for member in self.public_roster
                if member.portrait and member.portrait.approved_for_publication
            }
        )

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
    website = models.URLField(
        "Web del patrocinador",
        blank=True,
        help_text="Al pulsar el logo se abre esta web. Si está vacía, se abre su ficha en el club.",
    )
    section_name = SectionPage.Section.SPONSORS
    api_fields = EditorialPage.api_fields + [APIField("website")]
    content_panels = EditorialPage.content_panels + [FieldPanel("website")]

    class Meta:
        verbose_name = "Patrocinador"


class StoryMilestone(Orderable):
    page = ParentalKey(HomePage, on_delete=models.CASCADE, related_name="milestones")
    year = models.PositiveSmallIntegerField("Año")
    description = models.CharField("Hito", max_length=300)
    timeline_title = models.CharField("Título breve para la portada", max_length=72, blank=True)
    timeline_label = models.CharField("Etiqueta para la portada", max_length=24, blank=True)
    highlight = models.BooleanField(
        "Hito destacado", default=False, help_text="Se resalta en la línea temporal."
    )
    image = models.ForeignKey(
        "club.PublicImage",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name="Foto del hito",
    )
    panels = [
        FieldPanel("year"),
        FieldPanel("description"),
        FieldPanel("timeline_title"),
        FieldPanel("timeline_label"),
        FieldPanel("highlight"),
        FieldPanel("image"),
    ]


class ClubFigure(Orderable):
    page = ParentalKey(InfoPage, on_delete=models.CASCADE, related_name="figures")
    value = models.CharField("Cifra", max_length=12, help_text="Por ejemplo, +300 o 14.")
    label = models.CharField("Descripción", max_length=60)
    panels = [FieldPanel("value"), FieldPanel("label")]


class ClubHonour(Orderable):
    class Kind(models.TextChoices):
        TITLE = "title", "Título nacional"
        PODIUM = "podium", "Podio nacional"
        PROMOTION = "promotion", "Ascenso"
        AWARD = "award", "Distinción"

    page = ParentalKey(InfoPage, on_delete=models.CASCADE, related_name="honours")
    year = models.PositiveSmallIntegerField("Año")
    kind = models.CharField("Tipo", max_length=10, choices=Kind.choices)
    title = models.CharField("Logro", max_length=150)
    detail = models.CharField("Detalle", max_length=200, blank=True)
    image = models.ForeignKey(
        "club.PublicImage",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name="Foto del trofeo",
    )
    panels = [
        FieldPanel("year"),
        FieldPanel("kind"),
        FieldPanel("title"),
        FieldPanel("detail"),
        FieldPanel("image"),
    ]


class ClubFeature(Orderable):
    page = ParentalKey(InfoPage, on_delete=models.CASCADE, related_name="features")
    title = models.CharField("Título", max_length=80)
    text = models.TextField("Texto", max_length=400)
    image = models.ForeignKey(
        "club.PublicImage",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name="Foto",
    )
    link_url = models.URLField("Enlace (opcional)", blank=True)
    link_label = models.CharField("Texto del enlace", max_length=40, blank=True)
    panels = [
        FieldPanel("title"),
        FieldPanel("text"),
        FieldPanel("image"),
        FieldPanel("link_url"),
        FieldPanel("link_label"),
    ]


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
    instagram_handle = models.CharField(
        "Usuario de Instagram",
        max_length=30,
        blank=True,
        validators=[
            RegexValidator(r"^[A-Za-z0-9._]+$", "Escribe solo el usuario, sin @ ni enlace.")
        ],
    )
    birth_date = models.DateField("Fecha de nacimiento", null=True, blank=True)
    birthplace = models.CharField("Lugar de nacimiento", max_length=120, blank=True)
    country = models.CharField("País", max_length=60, blank=True)
    height_m = models.DecimalField(
        "Altura (m)",
        max_digits=3,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("1.00"))],
    )
    weight_kg = models.DecimalField(
        "Peso (kg)",
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("30.0"))],
    )
    previous_club = models.CharField(
        "Club de procedencia (si es nueva incorporación)", max_length=150, blank=True
    )
    portrait = models.ForeignKey(
        PublicImage,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name="Fotografía pública aprobada",
    )
    is_public = models.BooleanField("Mostrar en la plantilla pública", default=False)
    panels = [
        FieldPanel(name)
        for name in (
            "name",
            "number",
            "position",
            "portrait",
            "is_public",
            "instagram_handle",
            "birth_date",
            "birthplace",
            "country",
            "height_m",
            "weight_kg",
            "previous_club",
        )
    ]

    @property
    def instagram_url(self):
        return (
            f"https://www.instagram.com/{self.instagram_handle}/" if self.instagram_handle else ""
        )

    @property
    def age(self):
        if not self.birth_date:
            return None
        today = timezone.localdate()
        born = self.birth_date
        return today.year - born.year - ((today.month, today.day) < (born.month, born.day))

    @property
    def position_group(self):
        position = self.position.lower()
        for key, label in POSITION_GROUPS:
            if key in position:
                return label
        return ""

    @property
    def is_goalkeeper(self):
        return self.position.lower() in GOALKEEPER_POSITIONS

    def get_url(self):
        return self.page.url + self.page.reverse_subpage("player", args=(self.pk,))


class PublicTeamStaff(Orderable):
    page = ParentalKey(TeamPage, on_delete=models.CASCADE, related_name="staff")
    role = models.CharField("Cargo", max_length=100)
    name = models.CharField("Nombre público", max_length=150)
    portrait = models.ForeignKey(
        PublicImage,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name="Fotografía pública aprobada",
    )
    is_public = models.BooleanField("Mostrar en el cuerpo técnico", default=False)
    panels = [
        FieldPanel("role"),
        FieldPanel("name"),
        FieldPanel("portrait"),
        FieldPanel("is_public"),
    ]
