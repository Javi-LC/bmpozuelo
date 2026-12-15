import hashlib
import json
from datetime import date, datetime, time
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.html import format_html
from wagtail.models import Collection, Site

from club.models import (
    SHOP_INTRO_PLACEHOLDER,
    BoardMember,
    ClubFeature,
    ClubFigure,
    ClubHonour,
    ClubSettings,
    HomePage,
    InfoPage,
    LegalPage,
    MatchPage,
    NewsPage,
    ProductPage,
    ProductVariant,
    PublicImage,
    PublicRosterMember,
    PublicTeamStaff,
    SectionPage,
    SizeGuide,
    SponsorPage,
    StoryMilestone,
    TeamPage,
)

CLUB_BODY = (
    "<p>El Club Balonmano Pozuelo de Calatrava nace en 2007 con un objetivo: promover el "
    "balonmano entre deportistas de todas las edades en nuestra región. Hoy reúne a más de "
    "300 deportistas, desde la escuela hasta la Liga Guerreras Iberdrola, la máxima "
    "categoría del balonmano femenino español.</p>"
    "<h2>La cantera, nuestro mayor tesoro</h2>"
    "<p>Tres campeonatos de España, un subcampeonato, un tercer puesto, nueve fases "
    "finales y veinte campeonatos regionales avalan el trabajo de base del club.</p>"
    "<h2>Más allá de la pista</h2>"
    "<p>Cada agosto organizamos la Spartan Handball Cup, uno de los mayores torneos de "
    "pretemporada del país, con más de 1.000 deportistas y familias. También llevamos "
    "campus y talleres de verano a Valenzuela, Carrión, Miguelturra, Torralba y Ballesteros "
    "de Calatrava.</p>"
    "<p>Muchas de nuestras jugadoras estudian en la UCLM y forman parte de su selección "
    "universitaria. Cada Navidad visitamos a los niños ingresados en el Hospital General de "
    "Ciudad Real y colaboramos con asociaciones benéficas.</p>"
)


ROSTER_FIELDS = {
    "name": "",
    "number": None,
    "position": "",
    "instagram_handle": "",
    "birth_date": None,
    "birthplace": "",
    "country": "",
    "height_m": None,
    "weight_kg": None,
    "previous_club": "",
}


def team_body(row):
    text = f"<p>{row['title']}"
    if row.get("competition"):
        text += f", en {row['competition']}"
    text += f". Temporada 2026/27 con {row['players']} componentes.</p>"
    return text


class Command(BaseCommand):
    help = "Importa recursos curados del club sin sobrescribir ediciones existentes."

    def add_arguments(self, parser):
        parser.add_argument("--source", type=Path, default=settings.BASE_DIR / "resources" / "club")
        parser.add_argument(
            "--publish", action="store_true", help="Publica los contenidos importados."
        )

    @transaction.atomic
    def handle(self, *args, **options):
        source = options["source"].resolve()
        content_path = source / "content.json"
        if not content_path.is_file():
            raise CommandError("Falta el manifiesto de recursos curados.")
        content = json.loads(content_path.read_text(encoding="utf-8"))
        self.staff_rows = content.get("staff", [])
        # Validar todos los archivos antes de escribir BD o almacenamiento.
        for entry in content["images"].values():
            file = (source / entry["file"]).resolve()
            if not file.is_relative_to(source) or not file.is_file():
                raise CommandError("Ruta de recurso inválida.")
            if hashlib.sha256(file.read_bytes()).hexdigest() != entry["sha256"]:
                raise CommandError(f"El recurso {entry['file']} no coincide con su manifiesto.")
        call_command("bootstrap_club", stdout=self.stdout)
        home = HomePage.objects.get()
        site = Site.objects.get(is_default_site=True)
        images = {}
        for key, entry in content["images"].items():
            reference = f"ASSETS-20261014-{key}"
            image = PublicImage.objects.filter(rights_reference=reference).first()
            if image is None:
                with (source / entry["file"]).open("rb") as file:
                    image = PublicImage(
                        title=key,
                        collection=Collection.get_first_root_node(),
                        credit=entry.get("credit", "Material facilitado por el club"),
                        rights_reference=reference,
                        approved_for_publication=True,
                        description=entry.get("alt", ""),
                    )
                    image.file.save(Path(entry["file"]).name, File(file), save=True)
            images[key] = image

        config = ClubSettings.for_site(site)
        configure_instagram = not config.instagram_url and not config.instagram_posts
        if config.club_name == "BM Pozuelo":
            config.club_name = "BM Pozuelo de Calatrava"
        for key, value in {
            "crest": images["club-crest"],
            "venue": "Pabellón Municipal Las Espartanas",
            "instagram_url": "https://www.instagram.com/bmpozuelocva/",
            "twitter_url": "https://x.com/BMPozueloCva",
            **content.get("settings", {}),
        }.items():
            if not getattr(config, key):
                setattr(config, key, value)
        if configure_instagram:
            config.instagram_posts = [("post", row) for row in content.get("instagram_posts", [])]
        config.save()
        home_changed = False
        if not home.headline:
            home_changed = True
            home.headline = "Las Espartanas llegan a la élite"
            home.season_label = "TEMPORADA 2026/27 · LIGA GUERRERAS IBERDROLA"
            home.hero_image = images["club-poster"]
            home.introduction = (
                "Soliss BM Pozuelo de Calatrava estrena temporada en la Liga Guerreras Iberdrola. "
                "Un proyecto nacido desde la cantera, con identidad propia y una "
                "afición que nos acompaña."
            )
        if not StoryMilestone.objects.filter(page=home).exists():
            for i, row in enumerate(content["milestones"]):
                StoryMilestone.objects.create(
                    page=home,
                    year=row["year"],
                    description=row["description"],
                    timeline_title=row.get("timeline_title", ""),
                    timeline_label=row.get("timeline_label", ""),
                    highlight=row.get("highlight", False),
                    image=images.get(row.get("image")),
                    sort_order=i,
                )
            home_changed = True
        else:
            home_changed = (
                self.complete_images(
                    StoryMilestone.objects.filter(page=home),
                    content["milestones"],
                    "description",
                    images,
                )
                or home_changed
            )
        if home_changed:
            self.save_page(home, options["publish"])

        club = InfoPage.objects.child_of(home).get(slug="club")
        club_changed = False
        if not club.body:
            club_changed = True
            club.purpose = "club"
            club.body = CLUB_BODY
            for i, row in enumerate(content["board"]):
                BoardMember.objects.get_or_create(
                    page=club, role=row["role"], name=row["name"], defaults={"sort_order": i}
                )
        if not ClubFigure.objects.filter(page=club).exists():
            club_changed = True
            for i, (value, label) in enumerate(content["figures"]):
                ClubFigure.objects.create(page=club, value=value, label=label, sort_order=i)
        if not ClubHonour.objects.filter(page=club).exists():
            club_changed = True
            for i, row in enumerate(content["honours"]):
                ClubHonour.objects.create(
                    page=club,
                    year=row["year"],
                    kind=row["kind"],
                    title=row["title"],
                    detail=row["detail"],
                    image=images.get(row.get("image")),
                    sort_order=i,
                )
        else:
            club_changed = (
                self.complete_images(
                    ClubHonour.objects.filter(page=club), content["honours"], "title", images
                )
                or club_changed
            )
        if not ClubFeature.objects.filter(page=club).exists():
            club_changed = True
            for i, row in enumerate(content["features"]):
                ClubFeature.objects.create(
                    page=club,
                    title=row["title"],
                    text=row["text"],
                    image=images.get(row.get("image")),
                    sort_order=i,
                )
        if not club.tagline and not club.hero_image_id:
            club_changed = True
            club.tagline = content["club_page"]["tagline"]
            club.hero_image = images[content["club_page"]["hero_image"]]
        if club_changed:
            self.save_page(club, options["publish"])
        self.info_page(
            home,
            "escuela",
            "Escuela e información",
            "membership",
            (
                "<h2>Escuelas deportivas municipales 2026/27</h2>"
                "<p>El documento municipal facilitado reúne el formulario en blanco, los horarios "
                "y la información de las escuelas deportivas, incluida la modalidad de "
                "balonmano.</p>"
                "<p>El plazo indicado en ese documento fue del 14 al 28 de agosto de 2026. "
                "Consulta con la organización municipal la disponibilidad y las "
                "posibles actualizaciones.</p>"
                "<p>Esta página no recoge inscripciones ni datos personales; la "
                "tramitación corresponde "
                "al canal municipal indicado en el documento.</p>"
            ),
            options["publish"],
        )
        self.info_page(
            home,
            "tienda",
            "Tienda del club",
            "shop",
            SHOP_INTRO_PLACEHOLDER,
            options["publish"],
        )

        for slug, row in content.get("info_pages", {}).items():
            info = InfoPage.objects.child_of(home).filter(slug=slug).first()
            if info and not info.tagline and not info.hero_image_id:
                info.tagline = row["tagline"]
                info.hero_image = images[row["hero_image"]]
                self.save_page(info, options["publish"])
        self.import_shop(home, content, images, options["publish"])
        for slug, body in content.get("legal_pages", {}).items():
            legal = LegalPage.objects.child_of(home).filter(slug=slug).first()
            if legal:
                legal = legal.get_latest_revision_as_object()
            if legal and not legal.live and not legal.body:
                # Los textos legales son borradores: los publica el club tras revisarlos.
                legal.body = body
                legal.version = "Borrador 0.1"
                legal.save_revision()

        sections = {p.section: p for p in SectionPage.objects.child_of(home)}
        teams = {}
        for row in content["teams"]:
            slug = row["slug"]
            team = TeamPage.objects.child_of(sections["teams"]).filter(slug=slug).first()
            if team is None:
                image_key = row.get("image", "club-crest")
                team = sections["teams"].add_child(
                    instance=TeamPage(
                        title=row["title"],
                        slug=slug,
                        category=row["category"],
                        season="2026/2027",
                        group=row["group"],
                        featured=row.get("featured", False),
                        competition=row.get("competition", ""),
                        image=images[image_key],
                        image_alt=content["images"][image_key].get("alt", "Escudo del club"),
                        sponsor_name=row.get("sponsor_name", ""),
                        body=team_body(row),
                        live=False,
                    )
                )
                if slug == "primer-equipo-femenino":
                    for i, player in enumerate(content["roster"]):
                        PublicRosterMember.objects.create(
                            page=team,
                            portrait=images.get(player["image"]),
                            is_public=True,
                            sort_order=i,
                            **{
                                key: player.get(key) or default
                                for key, default in ROSTER_FIELDS.items()
                            },
                        )
                    for i, row in enumerate(content["staff"]):
                        PublicTeamStaff.objects.create(
                            page=team,
                            role=row["role"],
                            name=row["name"],
                            portrait=images.get(row.get("image")),
                            is_public=True,
                            sort_order=i,
                        )
                self.save_page(team, options["publish"])
            else:
                if row.get("image") not in (None, "club-crest", "club-poster"):
                    self.replace_placeholder(team, images, row["image"], options["publish"])
                if slug == "primer-equipo-femenino":
                    self.complete_roster(team, content["roster"], images, options["publish"])
            teams[slug] = team

        sponsors_section = sections["sponsors"]
        if not sponsors_section.body and content.get("sponsors_page"):
            sponsors_section.introduction = content["sponsors_page"]["introduction"]
            sponsors_section.body = content["sponsors_page"]["body"]
            self.save_page(sponsors_section, options["publish"])
        for row in content["sponsors"]:
            existing = (
                SponsorPage.objects.child_of(sponsors_section).filter(slug=row["slug"]).first()
            )
            if existing:
                if row.get("website") and not existing.website:
                    existing.website = row["website"]
                    self.save_page(existing, options["publish"])
                continue
            image = images.get(row.get("image"))
            sponsor = sections["sponsors"].add_child(
                instance=SponsorPage(
                    title=row["name"],
                    slug=row["slug"],
                    website=row.get("website", ""),
                    image=image,
                    image_alt=f"Logotipo de {row['name']}" if image else "",
                    live=False,
                    body="<p>Patrocinador o colaborador incluido en los materiales del club.</p>",
                )
            )
            self.save_page(sponsor, options["publish"])
        first_team = teams["primer-equipo-femenino"]
        for row in content["calendar"]:
            slug = f"jornada-{row['round']:02}-2026-27"
            if MatchPage.objects.child_of(sections["matches"]).filter(slug=slug).exists():
                continue
            date = datetime.strptime(row["date"], "%d/%m/%y").date()
            match = sections["matches"].add_child(
                instance=MatchPage(
                    title=(
                        f"Soliss BM Pozuelo – {row['opponent']}"
                        if row["home"]
                        else f"{row['opponent']} – Soliss BM Pozuelo"
                    ),
                    slug=slug,
                    team=first_team,
                    opponent=row["opponent"],
                    opponent_badge=images[row["badge"]],
                    competition="Liga Guerreras Iberdrola",
                    round_number=row["round"],
                    starts_at=timezone.make_aware(datetime.combine(date, time.min)),
                    time_confirmed=False,
                    home_game=row["home"],
                    venue="Pabellón Municipal Las Espartanas"
                    if row["home"]
                    else "Instalación del equipo rival, pendiente de confirmar",
                    source_label="Guía RFEBM de la Liga Guerreras Iberdrola 2026/27, página 77",
                    live=False,
                )
            )
            self.save_page(match, options["publish"])

        self.import_news(sections["news"], content, images, options["publish"])
        self.stdout.write(
            self.style.SUCCESS(
                "Recursos importados. Se conservan ediciones existentes; no se "
                "inventan horarios ni resultados."
            )
        )

    def import_news(self, section, content, images, publish):
        lead_slug = "espartanas-liga-guerreras-2026-27"
        for slug, title, category, image_key, summary, body in (
            (
                lead_slug,
                "Las Espartanas, en la Liga Guerreras Iberdrola",
                "first_team",
                "club-pina",
                "Soliss Pozuelo de Calatrava afronta su primera temporada en la élite.",
                "<p>La guía oficial de 2026/27 presenta al club manchego en la Liga "
                "Guerreras Iberdrola. "
                "El proyecto dirigido por Eusebio Angulo mantiene al equipo y al trabajo colectivo "
                "como protagonistas de esta nueva etapa.</p><p>La plantilla y el "
                "cuerpo técnico se pueden "
                "consultar en la sección Equipos.</p>",
            ),
            (
                "calendario-2026-27",
                "Las 26 jornadas de la temporada 2026/27",
                "first_team",
                "club-aficion",
                "Consulta los rivales y las fechas incluidos en la guía oficial de la liga.",
                "<p>La sección Partidos reúne las 26 jornadas del calendario publicado "
                "en la guía RFEBM. "
                "Los horarios y resultados que no están confirmados se muestran como "
                "pendientes.</p>",
            ),
            (
                "escuelas-municipales-2026-27",
                "Información de las escuelas deportivas municipales",
                "academy",
                "club-campus",
                "Formulario en blanco y horarios municipales de la temporada 2026/27.",
                "<p>El documento municipal facilitado incluye balonmano entre las "
                "modalidades de la escuela. "
                "El plazo publicado, del 14 al 28 de agosto, ha terminado. Consulta las posibles "
                "actualizaciones con la organización municipal.</p>",
            ),
        ):
            existing = NewsPage.objects.child_of(section).filter(slug=slug).first()
            if existing:
                self.replace_placeholder(existing, images, image_key, publish)
                continue
            news = section.add_child(
                instance=NewsPage(
                    title=title,
                    slug=slug,
                    category=category,
                    image=images[image_key],
                    image_alt=content["images"][image_key].get("alt", "Foto del club"),
                    summary=summary,
                    body=body,
                    published_date=date(2026, 10, 14),
                    display_order=1 if slug == lead_slug else None,
                    live=False,
                )
            )
            self.save_page(news, publish)

        posts = {
            row["url"].rstrip("/").rsplit("/", 1)[-1]: row
            for row in content.get("instagram_posts", [])
        }
        for row in content.get("news_from_instagram", []):
            if NewsPage.objects.child_of(section).filter(slug=row["slug"]).exists():
                continue
            post = posts[row["post"]]
            image = PublicImage.objects.filter(
                rights_reference=f"INSTAGRAM-BMPOZUELO-{row['post']}",
                approved_for_publication=True,
            ).first()
            news = section.add_child(
                instance=NewsPage(
                    title=post["title"],
                    slug=row["slug"],
                    category=row["category"],
                    summary=row.get("summary", post.get("summary", "")),
                    body=format_html(
                        '<p><a href="{}">Publicación original del club</a></p>', post["url"]
                    ),
                    published_date=date.fromisoformat(post["published_on"]),
                    image=image,
                    image_alt=image.description if image else "",
                    live=False,
                )
            )
            self.save_page(news, publish)

    def replace_placeholder(self, page, images, image_key, publish):
        """Cambia el escudo o cartel puestos de relleno por la foto definitiva."""
        placeholders = {images["club-crest"].pk, images["club-poster"].pk}
        if page.image_id not in placeholders or images[image_key].pk == page.image_id:
            return
        page.image = images[image_key]
        page.image_alt = images[image_key].description or page.image_alt
        self.save_page(page, publish)

    def import_shop(self, home, content, images, publish):
        shop = InfoPage.objects.child_of(home).filter(purpose=InfoPage.Purpose.SHOP).first()
        if shop is None:
            return
        guides = {}
        for row in content.get("size_guides", []):
            guide = SizeGuide.objects.filter(name=row["name"]).first()
            if guide is None:
                guide = SizeGuide.objects.create(
                    name=row["name"], table=[("table", table) for table in row["tables"]]
                )
            guides[row["slug"]] = guide
        if not shop.tagline and not shop.hero_image_id and content.get("shop_page"):
            shop.tagline = content["shop_page"]["tagline"]
            shop.hero_image = images[content["shop_page"]["hero_image"]]
            self.save_page(shop, publish)
        for row in content.get("products", []):
            if ProductPage.objects.child_of(shop).filter(slug=row["slug"]).exists():
                continue
            image = images.get(row.get("image"))
            product = shop.add_child(
                instance=ProductPage(
                    title=row["title"],
                    slug=row["slug"],
                    kind=row.get("kind", ProductPage.Kind.PHYSICAL),
                    category=row["category"],
                    summary=row["summary"],
                    body=row["body"],
                    image=image,
                    image_alt=content["images"][row["image"]]["alt"] if image else "",
                    price=row.get("price"),
                    member_price=row.get("member_price"),
                    personalization_price=row.get("personalization_price"),
                    minimum_amount=row.get("minimum_amount") or "5.00",
                    size_guide=guides.get(row.get("size_guide")),
                    live=False,
                )
            )
            for i, label in enumerate(row.get("sizes", [])):
                ProductVariant.objects.create(page=product, label=label, sort_order=i)
            self.save_page(product, publish)

    def complete_images(self, queryset, rows, text_field, images):
        """Añade fotos y destacados a filas existentes que coincidan por año y texto."""
        changed = False
        by_key = {(row["year"], row[text_field]): row for row in rows}
        for item in queryset:
            row = by_key.get((item.year, getattr(item, text_field)))
            if row is None:
                continue
            if row.get("image") and item.image_id is None:
                item.image = images[row["image"]]
                changed = True
            if row.get("highlight") and hasattr(item, "highlight") and not item.highlight:
                item.highlight = True
                changed = True
            if isinstance(item, StoryMilestone):
                for field in ("timeline_title", "timeline_label"):
                    if row.get(field) and not getattr(item, field):
                        setattr(item, field, row[field])
                        changed = True
            item.save()
        return changed

    def complete_roster(self, team, roster, images, publish):
        """Rellena datos vacíos de la plantilla existente sin pisar ediciones del club."""
        existing = {member.number: member for member in team.roster.all()}
        changed = False
        for i, player in enumerate(roster):
            member = existing.get(player["number"])
            if member is None:
                PublicRosterMember.objects.create(
                    page=team,
                    portrait=images.get(player["image"]),
                    is_public=True,
                    sort_order=i,
                    **{key: player.get(key) or default for key, default in ROSTER_FIELDS.items()},
                )
                changed = True
                continue
            for key in ROSTER_FIELDS:
                if player.get(key) and getattr(member, key) in ("", None):
                    setattr(member, key, player[key])
                    changed = True
            if member.portrait_id is None and images.get(player.get("image")):
                member.portrait = images[player["image"]]
                changed = True
            member.save()
        for row in self.staff_rows:
            staff = team.staff.filter(name=row["name"], portrait__isnull=True).first()
            if staff and images.get(row.get("image")):
                staff.portrait = images[row["image"]]
                staff.save()
                changed = True
        if changed:
            self.save_page(team, publish)

    def save_page(self, page, publish):
        revision = page.save_revision()
        if publish:
            revision.publish()

    def info_page(self, parent, slug, title, purpose, body, publish):
        if parent.get_children().filter(slug=slug).exists():
            return
        page = parent.add_child(
            instance=InfoPage(title=title, slug=slug, purpose=purpose, body=body, live=False)
        )
        self.save_page(page, publish)
