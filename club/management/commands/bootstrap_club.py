from urllib.parse import urlparse

from django.conf import settings
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from wagtail.models import Collection, GroupCollectionPermission, GroupPagePermission, Page, Site

from club.models import ClubSettings, HomePage, InfoPage, LegalPage, SectionPage


class Command(BaseCommand):
    help = (
        "Crea el árbol inicial y grupos editoriales sin sobrescribir contenidos ni crear usuarios."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        home = HomePage.objects.first()
        if home is None:
            default_site = Site.objects.filter(is_default_site=True).first()
            if default_site and default_site.root_page.specific_class is not Page:
                raise CommandError("Ya existe un sitio con contenidos. Configúralo manualmente.")
            home = Page.get_first_root_node().add_child(
                instance=HomePage(title="Inicio", slug="inicio", live=True)
            )
            home.save_revision().publish()

        parsed = urlparse(settings.SITE_URL)
        site, created = Site.objects.get_or_create(
            is_default_site=True,
            defaults={
                "hostname": parsed.hostname,
                "port": parsed.port or (443 if parsed.scheme == "https" else 80),
                "root_page": home,
                "site_name": "BM Pozuelo",
            },
        )
        if not created and site.root_page.specific_class is Page:
            site.root_page = home
            site.hostname = parsed.hostname
            site.port = parsed.port or (443 if parsed.scheme == "https" else 80)
            site.site_name = "BM Pozuelo"
            site.save()
        ClubSettings.for_site(site)

        for title, slug, section in (
            ("Noticias", "noticias", "news"),
            ("Equipos", "equipos", "teams"),
            ("Partidos", "partidos", "matches"),
            ("Patrocinadores", "patrocinadores", "sponsors"),
        ):
            if not home.get_children().filter(slug=slug).exists():
                page = home.add_child(instance=SectionPage(title=title, slug=slug, section=section))
                page.save_revision().publish()
        if not home.get_children().filter(slug="club").exists():
            home.add_child(
                instance=InfoPage(title="El club", slug="club", live=False)
            ).save_revision()
        for title, slug, kind in (
            ("Aviso legal", "aviso-legal", "notice"),
            ("Privacidad", "privacidad", "privacy"),
            ("Cookies", "cookies", "cookies"),
            ("Accesibilidad", "accesibilidad", "accessibility"),
        ):
            if not home.get_children().filter(slug=slug).exists():
                home.add_child(
                    instance=LegalPage(title=title, slug=slug, kind=kind, live=False)
                ).save_revision()

        access_admin = Permission.objects.get(
            content_type__app_label="wagtailadmin", codename="access_admin"
        )
        for name, codenames in (
            ("Redacción del club", ("add_page", "change_page")),
            ("Publicación del club", ("add_page", "change_page", "publish_page", "lock_page")),
        ):
            group, _ = Group.objects.get_or_create(name=name)
            group.permissions.add(access_admin)
            for codename in ("add_image", "change_image", "choose_image"):
                permission = Permission.objects.get(
                    content_type__app_label="wagtailimages", codename=codename
                )
                GroupCollectionPermission.objects.get_or_create(
                    group=group, collection=Collection.get_first_root_node(), permission=permission
                )
            for codename in codenames:
                permission = Permission.objects.get(
                    content_type__app_label="wagtailcore", codename=codename
                )
                GroupPagePermission.objects.get_or_create(
                    group=group, page=home, permission=permission
                )
        shop_group, _ = Group.objects.get_or_create(name="Tienda del club")
        shop_group.permissions.add(
            access_admin,
            *Permission.objects.filter(
                content_type__app_label="shop",
                codename__in=("view_order", "change_order", "change_shopsettings"),
            ),
        )
        support_group, _ = Group.objects.get_or_create(name="Socios y patrocinio")
        support_group.permissions.add(
            access_admin,
            *Permission.objects.filter(
                content_type__app_label="support",
                codename__in=(
                    "view_membershiprequest",
                    "change_membershiprequest",
                    "delete_membershiprequest",
                    "view_sponsorshiprequest",
                    "change_sponsorshiprequest",
                    "delete_sponsorshiprequest",
                    "change_supportsettings",
                ),
            ),
        )
        self.stdout.write(
            self.style.SUCCESS(
                "Base creada. Textos legales en borrador. Asigna grupos a cuentas individuales."
            )
        )
