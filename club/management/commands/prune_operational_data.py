from datetime import timedelta

from axes.models import AccessAttempt, AccessFailureLog, AccessLog
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone


class Command(BaseCommand):
    help = "Elimina sesiones caducadas e intentos antiguos. No elimina contenidos ni cuentas."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=30)

    def handle(self, *args, **options):
        days = options["days"]
        if days < 1:
            raise CommandError("--days debe ser al menos 1.")
        cutoff = timezone.now() - timedelta(days=days)
        call_command("clearsessions", verbosity=0)
        count = 0
        for model in (AccessAttempt, AccessFailureLog, AccessLog):
            count += model.objects.filter(attempt_time__lt=cutoff).delete()[0]
        self.stdout.write(self.style.SUCCESS(f"Eliminados {count} registros operativos antiguos."))
