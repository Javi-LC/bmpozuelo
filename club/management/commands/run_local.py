import os
import socket
import webbrowser
from pathlib import Path
from threading import Event, Thread
from urllib.request import urlopen

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

from club.models import HomePage


def open_when_ready(base_url, stopped):
    while not stopped.wait(0.3):
        try:
            with urlopen(f"{base_url}/health/ready/", timeout=1) as response:
                ready = response.status == 200
        except OSError:
            continue
        if ready and not stopped.is_set():
            webbrowser.open(f"{base_url}/")
            webbrowser.open(f"{base_url}/admin/")
            return


class Command(BaseCommand):
    help = "Prepara la base local e inicia la web pública y el panel de administración."

    def add_arguments(self, parser):
        parser.add_argument("--port", type=int, default=8000, help="Puerto local del servidor.")
        parser.add_argument("--no-browser", action="store_true", help="No abrir el navegador.")
        parser.add_argument(
            "--noinput",
            action="store_true",
            help="Crear la primera cuenta con las variables DJANGO_SUPERUSER_*.",
        )

    def handle(self, *args, **options):
        database = settings.DATABASES["default"]
        if (
            not settings.DEBUG
            or database["ENGINE"] != "django.db.backends.sqlite3"
            or Path(database["NAME"]).resolve() != settings.BASE_DIR / "db.sqlite3"
        ):
            raise CommandError(
                "El lanzador requiere la base local db.sqlite3 y el modo desarrollo."
            )

        port = options["port"]
        if not 1 <= port <= 65535:
            raise CommandError("El puerto debe estar entre 1 y 65535.")
        with socket.socket() as probe:
            probe.settimeout(0.5)
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                raise CommandError(
                    f"No se puede usar el puerto {port}. Cierra el servidor anterior "
                    "o ejecuta iniciar-windows.cmd --port 8001."
                )

        base_url = f"http://localhost:{port}"
        settings.SITE_URL = base_url
        settings.WAGTAILADMIN_BASE_URL = base_url
        call_command("migrate", interactive=False, stdout=self.stdout)
        if not HomePage.objects.exists():
            call_command("import_club_assets", publish=True, stdout=self.stdout)

        if not get_user_model().objects.filter(is_superuser=True, is_active=True).exists():
            self.stdout.write("Primera ejecución: crea una cuenta para el panel.")
            if options["noinput"] and not all(
                os.environ.get(key)
                for key in ("DJANGO_SUPERUSER_USERNAME", "DJANGO_SUPERUSER_PASSWORD")
            ):
                raise CommandError("Indica el usuario y la contraseña o inicia sin --noinput.")
            account_options = {}
            if options["noinput"]:
                account_options["email"] = os.environ.get("DJANGO_SUPERUSER_EMAIL", "")
            call_command(
                "createsuperuser",
                interactive=not options["noinput"],
                stdout=self.stdout,
                **account_options,
            )

        self.stdout.write(f"Web pública  {base_url}/")
        self.stdout.write(f"Panel        {base_url}/admin/")
        self.stdout.write("Pulsa Ctrl+C en esta ventana para detener el servidor.")
        stopped = Event()
        if not options["no_browser"]:
            Thread(target=open_when_ready, args=(base_url, stopped), daemon=True).start()
        try:
            call_command("runserver", f"127.0.0.1:{port}", use_reloader=False, stdout=self.stdout)
        finally:
            stopped.set()
