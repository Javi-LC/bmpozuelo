from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.utils.html import strip_tags
from wagtail.models import Site

from club.models import ClubSettings, LegalPage


class Command(BaseCommand):
    help = "Comprueba datos y textos legales publicados; no sustituye revisión jurídica."

    def handle(self, *args, **options):
        site = Site.objects.filter(is_default_site=True).first()
        if site is None:
            raise CommandError("Ejecuta bootstrap_club y configura el sitio.")
        config = ClubSettings.for_site(site)
        missing = [
            name
            for name in (
                "legal_name",
                "tax_id",
                "address",
                "registry",
                "contact_email",
                "privacy_email",
            )
            if not getattr(config, name).strip()
        ]
        pages = LegalPage.objects.live().public().descendant_of(site.root_page)
        for kind in LegalPage.Kind.values:
            candidates = pages.filter(kind=kind)
            if candidates.count() != 1:
                missing.append(f"Texto legal único y público: {kind}")
                continue
            page = candidates.get()
            if (
                not strip_tags(page.body).strip()
                or not page.version.strip()
                or not page.reviewed_on
            ):
                missing.append(f"Contenido, versión y revisión: {kind}")
            elif page.reviewed_on > timezone.localdate():
                missing.append(f"Fecha de revisión futura: {kind}")
        if missing:
            raise CommandError("Pendiente antes de publicar: " + "; ".join(missing))
        self.stdout.write(
            self.style.SUCCESS(
                "Datos y textos presentes. Completa las revisiones documentadas antes de publicar."
            )
        )
