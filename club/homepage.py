from django.core.validators import RegexValidator
from wagtail import blocks
from wagtail.images.blocks import ImageChooserBlock

TEXT_FEATURES = ["h2", "h3", "bold", "italic", "ol", "ul", "link"]
STANDARD_SECTIONS = ("news", "matchday", "teams", "roster", "shop", "history", "school", "social")


class InstagramPostBlock(blocks.StructBlock):
    title = blocks.CharBlock(label="Titular", max_length=100)
    summary = blocks.TextBlock(label="Resumen propio", max_length=230, required=False)
    published_on = blocks.DateBlock(label="Fecha de la publicación")
    url = blocks.URLBlock(
        label="Enlace a la publicación o al reel",
        validators=[
            RegexValidator(
                r"\Ahttps://(?:www\.)?instagram\.com/(?:[A-Za-z0-9._]+/)?"
                r"(?:p|reel)/[A-Za-z0-9_-]+/?(?:[?#][^\s]*)?\Z",
                "Introduce el enlace HTTPS a una publicación o reel de Instagram.",
            ),
        ],
    )
    image = ImageChooserBlock(
        label="Miniatura aprobada (opcional)",
        required=False,
        help_text="Selecciona una imagen del club aprobada en Wagtail para esta publicación.",
    )

    class Meta:
        label = "Publicación de Instagram"
        icon = "image"


class HomepageSections(blocks.StreamBlock):
    matchday = blocks.StaticBlock(label="Partidos y club", template="club/homepage/matchday.html")
    news = blocks.StaticBlock(label="Actualidad", template="club/homepage/news.html")
    teams = blocks.StaticBlock(label="Equipos", template="club/homepage/teams.html")
    roster = blocks.StaticBlock(
        label="Plantilla del primer equipo", template="club/homepage/roster.html"
    )
    shop = blocks.StaticBlock(label="Tienda", template="club/homepage/shop.html")
    history = blocks.StaticBlock(label="Historia", template="club/homepage/history.html")
    school = blocks.StaticBlock(label="Escuela", template="club/homepage/school.html")
    social = blocks.StaticBlock(label="Redes sociales", template="club/homepage/social.html")
    text = blocks.StructBlock(
        [
            ("heading", blocks.CharBlock(label="Título", max_length=150)),
            ("body", blocks.RichTextBlock(label="Texto", features=TEXT_FEATURES)),
        ],
        label="Texto libre",
        icon="doc-full",
        template="club/homepage/text.html",
    )


def default_homepage_sections():
    return [(name, None) for name in STANDARD_SECTIONS]
