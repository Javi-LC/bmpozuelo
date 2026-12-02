from wagtail import blocks

TEXT_FEATURES = ["h2", "h3", "bold", "italic", "ol", "ul", "link"]
STANDARD_SECTIONS = ("matchday", "news", "teams", "shop", "history", "school", "social")


class HomepageSections(blocks.StreamBlock):
    matchday = blocks.StaticBlock(label="Partidos y club", template="club/homepage/matchday.html")
    news = blocks.StaticBlock(label="Actualidad", template="club/homepage/news.html")
    teams = blocks.StaticBlock(label="Equipos", template="club/homepage/teams.html")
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
