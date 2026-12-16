from datetime import timedelta

from axes.models import AccessAttempt, AccessFailureLog, AccessLog
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from support.models import MembershipRequest, SponsorshipRequest


class Command(BaseCommand):
    help = "Elimina sesiones, intentos y solicitudes antiguas. No elimina contenidos ni cuentas."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=30)
        parser.add_argument(
            "--request-days",
            type=int,
            default=365,
            help="Conservación de las solicitudes de socios y patrocinio.",
        )

    def handle(self, *args, **options):
        days = options["days"]
        request_days = options["request_days"]
        if days < 1 or request_days < 1:
            raise CommandError("--days y --request-days deben ser al menos 1.")
        cutoff = timezone.now() - timedelta(days=days)
        call_command("clearsessions", verbosity=0)
        count = 0
        for model in (AccessAttempt, AccessFailureLog, AccessLog):
            count += model.objects.filter(attempt_time__lt=cutoff).delete()[0]
        request_cutoff = timezone.now() - timedelta(days=request_days)
        for model in (MembershipRequest, SponsorshipRequest):
            count += model.objects.filter(created_at__lt=request_cutoff).delete()[0]
        self.stdout.write(self.style.SUCCESS(f"Eliminados {count} registros operativos antiguos."))
