from django.core.management.base import BaseCommand, CommandError
from wagtail.models import Site

from club.instagram import attach_previews
from club.models import ClubSettings


class Command(BaseCommand):
    help = "Descarga la foto de las publicaciones de Instagram seleccionadas que aún no tienen."

    def handle(self, *args, **options):
        site = Site.objects.filter(is_default_site=True).first()
        if site is None:
            raise CommandError("No hay sitio predeterminado en Wagtail.")
        config = ClubSettings.for_site(site)
        added = attach_previews(config)
        if added:
            # save() volvería a intentar las que faltan; guardamos solo el campo modificado.
            ClubSettings.objects.filter(pk=config.pk).update(instagram_posts=config.instagram_posts)
        self.stdout.write(f"Instagram: {added} fotos añadidas.")
