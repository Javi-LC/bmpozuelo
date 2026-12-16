import logging

from django.conf import settings
from django.core.mail import send_mail
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe
from wagtail.models import Site

from club.models import ClubSettings, LegalPage
from club.presentation import visible

from .forms import MembershipForm, SponsorshipForm
from .models import SupportSettings

logger = logging.getLogger(__name__)

FORMS = {
    "membership": {
        "form": MembershipForm,
        "template": "support/membership.html",
        "open": "membership_open",
        "subject": "Nueva solicitud de socio en la web",
        "admin": "membershiprequest:index",
    },
    "sponsorship": {
        "form": SponsorshipForm,
        "template": "support/sponsorship.html",
        "open": "sponsorship_open",
        "subject": "Nueva propuesta de patrocinio en la web",
        "admin": "sponsorshiprequest:index",
    },
}


def current_site(request):
    site = Site.find_for_request(request)
    if site is None:
        raise Http404
    return site


def accepts_requests(request, config, name):
    """Sin información de privacidad publicada no se recogen datos personales."""
    if not getattr(config, FORMS[name]["open"]):
        return False
    return (
        not settings.SUPPORT_REQUIRES_PRIVACY_PAGE
        or visible(LegalPage, request).filter(kind=LegalPage.Kind.PRIVACY).exists()
    )


@require_http_methods(["GET", "POST"])
@never_cache
def request_view(request, name):
    options = FORMS[name]
    site = current_site(request)
    config = SupportSettings.for_site(site)
    if not accepts_requests(request, config, name):
        status = 403 if request.method == "POST" else 200
        return render(request, options["template"], {"form": None}, status=status)
    form = options["form"](request.POST or None, site=site)
    if request.method == "POST" and form.is_valid():
        if not form.is_spam:
            item = form.save(commit=False)
            item.site = site
            item.privacy_accepted_at = timezone.now()
            item.save()
            notify(site, config, options)
        return redirect(f"support:{name}_done")
    return render(request, options["template"], {"form": form})


@require_safe
@never_cache
def done_view(request, name):
    current_site(request)
    return render(request, "support/done.html", {"sponsorship": name == "sponsorship"})


def notify(site, config, options):
    recipient = config.notification_email or ClubSettings.for_site(site).contact_email
    if not recipient:
        return
    try:
        send_mail(
            options["subject"],
            "Hay una solicitud nueva. Consulta los datos en el panel:\n"
            f"{settings.WAGTAILADMIN_BASE_URL}{reverse(options['admin'])}\n",
            None,
            [recipient],
        )
    except Exception as error:  # La solicitud ya está guardada aunque falle el correo.
        logger.error("No se pudo enviar el aviso de una solicitud: %s", type(error).__name__)
