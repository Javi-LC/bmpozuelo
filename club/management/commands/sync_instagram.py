import os
from time import sleep

from django.core.management.base import BaseCommand, CommandError
from wagtail.models import Site

from club.instagram import InstagramClient, InstagramSyncError, sync_instagram
from club.models import ClubSettings


class Command(BaseCommand):
    help = "Descarga y actualiza las publicaciones de la cuenta autorizada de Instagram."

    def add_arguments(self, parser):
        parser.add_argument("--watch", action="store_true", help="Actualiza el feed cada hora.")

    def handle(self, *args, **options):
        token = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "").strip()
        if not token:
            raise CommandError("Falta INSTAGRAM_ACCESS_TOKEN en el entorno del servidor.")
        site = Site.objects.filter(is_default_site=True).first()
        if site is None:
            raise CommandError("No hay sitio predeterminado en Wagtail.")
        try:
            client = InstagramClient(token, os.environ.get("INSTAGRAM_API_VERSION", "v25.0"))
        except InstagramSyncError as exc:
            raise CommandError(str(exc)) from None
        while True:
            try:
                count, missing = sync_instagram(ClubSettings.for_site(site), client)
            except InstagramSyncError as exc:
                if not options["watch"]:
                    raise CommandError(str(exc)) from None
                self.stderr.write(str(exc))
            else:
                self.stdout.write(f"Instagram: {count} publicaciones, {missing} sin miniatura.")
            if not options["watch"]:
                return
            sleep(3600)
