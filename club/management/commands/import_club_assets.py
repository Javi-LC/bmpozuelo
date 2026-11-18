import hashlib
import json
from datetime import datetime, time
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from wagtail.models import Collection, Site

from club.models import (
    BoardMember,
    ClubSettings,
    HomePage,
    InfoPage,
    MatchPage,
    NewsPage,
    PublicImage,
    PublicRosterMember,
    PublicTeamStaff,
    SectionPage,
    SponsorPage,
    StoryMilestone,
    TeamPage,
)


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
                        credit="Material facilitado por el club",
                        rights_reference=reference,
                        approved_for_publication=True,
                    )
                    image.file.save(Path(entry["file"]).name, File(file), save=True)
            images[key] = image

        config = ClubSettings.for_site(site)
        if config.club_name == "BM Pozuelo":
            config.club_name = "BM Pozuelo de Calatrava"
        for key, value in {
            "crest": images["club-crest"],
            "venue": "Pabellón Municipal Las Espartanas",
            "instagram_url": "https://www.instagram.com/bmpozuelocva/",
            "twitter_url": "https://x.com/BMPozueloCva",
        }.items():
            if not getattr(config, key):
                setattr(config, key, value)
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
        for year, text in (
            (
                2007,
                "Fundación del Club Balonmano Pozuelo de Calatrava, según la guía oficial RFEBM.",
            ),
            (2022, "El juvenil femenino se proclama campeón de España."),
            (2026, "Las Espartanas se incorporan a la Liga Guerreras Iberdrola."),
        ):
            _, created = StoryMilestone.objects.get_or_create(
                page=home, year=year, defaults={"description": text}
            )
            home_changed = home_changed or created
        if home_changed:
            self.save_page(home, options["publish"])

        club = InfoPage.objects.child_of(home).get(slug="club")
        if not club.body:
            club.purpose = "club"
            club.body = (
                "<p>El Club Balonmano Pozuelo de Calatrava se fundó en 2007. Su actividad une "
                "la formación desde la cantera y la competición, con el Pabellón Municipal "
                "Las Espartanas como punto de encuentro.</p>"
                "<p>En 2026/27, Soliss Pozuelo de Calatrava compite en la Liga "
                "Guerreras Iberdrola. "
                "Eusebio Angulo Sánchez-Herrera preside la entidad y dirige el primer "
                "equipo femenino.</p>"
                "<p>Fuente: guía oficial de la Liga Guerreras Iberdrola 2026/27 y "
                "materiales del club.</p>"
            )
            for i, row in enumerate(content["board"]):
                BoardMember.objects.get_or_create(
                    page=club, role=row["role"], name=row["name"], defaults={"sort_order": i}
                )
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
            (
                "<h2>La tienda está en preparación</h2>"
                "<p>Este espacio reunirá la equipación y el merchandising del club "
                "cuando se confirme "
                "el catálogo, los precios y la disponibilidad.</p>"
                "<p>Por ahora no se realizan compras, reservas ni pagos a través de esta web.</p>"
            ),
            options["publish"],
        )

        sections = {p.section: p for p in SectionPage.objects.child_of(home)}
        teams = {}
        for slug, title, category, competition, image_key in (
            (
                "primer-equipo-femenino",
                "Primer equipo femenino",
                "Sénior femenino",
                "Liga Guerreras Iberdrola",
                "club-poster",
            ),
            (
                "primer-equipo-masculino",
                "Primer equipo masculino",
                "Sénior masculino",
                "Primera Nacional",
                "club-crest",
            ),
            (
                "cantera-y-escuela",
                "Cantera y escuela",
                "Balonmano de base",
                "Escuelas deportivas municipales",
                "club-crest",
            ),
        ):
            team = TeamPage.objects.child_of(sections["teams"]).filter(slug=slug).first()
            if team is None:
                team = sections["teams"].add_child(
                    instance=TeamPage(
                        title=title,
                        slug=slug,
                        category=category,
                        season="2026/2027",
                        competition=competition,
                        image=images[image_key],
                        image_alt="Cartel oficial del club"
                        if image_key == "club-poster"
                        else "Escudo del club",
                        sponsor_name="Soliss BM Pozuelo"
                        if slug == "primer-equipo-femenino"
                        else "",
                        body=f"<p>{title}: balonmano y competición en Pozuelo de Calatrava.</p>",
                        live=False,
                    )
                )
                if slug == "primer-equipo-femenino":
                    for i, player in enumerate(content["roster"]):
                        PublicRosterMember.objects.create(
                            page=team,
                            name=player["name"],
                            number=player["number"],
                            position=player["position"],
                            portrait=images[player["image"]],
                            is_public=True,
                            sort_order=i,
                        )
                    for i, row in enumerate(content["staff"]):
                        PublicTeamStaff.objects.create(
                            page=team, **row, is_public=True, sort_order=i
                        )
                self.save_page(team, options["publish"])
            teams[slug] = team

        for row in content["sponsors"]:
            if SponsorPage.objects.child_of(sections["sponsors"]).filter(slug=row["slug"]).exists():
                continue
            sponsor = sections["sponsors"].add_child(
                instance=SponsorPage(
                    title=row["name"],
                    slug=row["slug"],
                    image=images[row["image"]],
                    image_alt=f"Logotipo de {row['name']}",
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

        for slug, title, category, image_key, summary, body in (
            (
                "espartanas-liga-guerreras-2026-27",
                "Las Espartanas, en la Liga Guerreras Iberdrola",
                "first_team",
                "club-poster",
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
                "club-crest",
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
                "club-crest",
                "Formulario en blanco y horarios municipales de la temporada 2026/27.",
                "<p>El documento municipal facilitado incluye balonmano entre las "
                "modalidades de la escuela. "
                "El plazo publicado, del 14 al 28 de agosto, ha terminado. Consulta las posibles "
                "actualizaciones con la organización municipal.</p>",
            ),
        ):
            if NewsPage.objects.child_of(sections["news"]).filter(slug=slug).exists():
                continue
            news = sections["news"].add_child(
                instance=NewsPage(
                    title=title,
                    slug=slug,
                    category=category,
                    image=images[image_key],
                    image_alt="Material oficial de BM Pozuelo",
                    summary=summary,
                    body=body,
                    published_date=datetime(2026, 10, 14).date(),
                    live=False,
                )
            )
            self.save_page(news, options["publish"])
        self.stdout.write(
            self.style.SUCCESS(
                "Recursos importados. Se conservan ediciones existentes; no se "
                "inventan horarios ni resultados."
            )
        )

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
