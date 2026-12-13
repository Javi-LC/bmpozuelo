from django.conf import settings
from django.db import connection
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils.xmlutils import SimplerXMLGenerator
from django.views.decorators.http import require_safe
from wagtail.models import Page, PageViewRestriction, Site

from .models import ClubSettings, PublicRendition
from .presentation import visible
from .seo import canonical_url


@require_safe
def club_metadata(request):
    site = Site.find_for_request(request)
    if site is None:
        raise Http404
    config = ClubSettings.for_site(site)
    response = JsonResponse(
        {
            name: getattr(config, name)
            for name in (
                "club_name",
                "legal_name",
                "tax_id",
                "address",
                "registry",
                "contact_email",
                "privacy_email",
            )
        }
    )
    response["Cache-Control"] = "no-store"
    return response


@require_safe
def readiness(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})


@require_safe
def public_image(request, file_path):
    # Nunca sirve originales, documentos ni rutas de disco arbitrarias.
    rendition = get_object_or_404(
        PublicRendition, file=f"images/{file_path}", image__approved_for_publication=True
    )
    try:
        response = FileResponse(rendition.file.open("rb"))
    except FileNotFoundError as exc:
        raise Http404 from exc
    # La revocación debe ser efectiva en nuevas peticiones: nada de caché pública persistente.
    response["Cache-Control"] = "no-store"
    return response


@require_safe
def robots_txt(request):
    site_url = settings.SITE_URL.rstrip("/")
    response = HttpResponse(
        f"User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /api/\n"
        f"Sitemap: {site_url}/sitemap.xml\n",
        content_type="text/plain; charset=utf-8",
    )
    return response


@require_safe
def sitemap_xml(request):
    site = Site.find_for_request(request)
    if site is None:
        raise Http404

    pages = visible(Page, request)
    restricted_paths = PageViewRestriction.objects.filter(
        page__path__startswith=site.root_page.path
    ).values_list("page__path", flat=True)
    for path in restricted_paths:
        pages = pages.exclude(path__startswith=path)
    pages = pages.specific().order_by("path")
    response = HttpResponse(content_type="application/xml; charset=utf-8")
    xml = SimplerXMLGenerator(response, encoding="utf-8")
    xml.startDocument()
    xml.startElement("urlset", {"xmlns": "http://www.sitemaps.org/schemas/sitemap/0.9"})
    for page in pages:
        url = canonical_url(page, request)
        if not url:
            continue
        xml.startElement("url", {})
        xml.startElement("loc", {})
        xml.characters(url)
        xml.endElement("loc")
        if page.last_published_at:
            xml.startElement("lastmod", {})
            xml.characters(page.last_published_at.date().isoformat())
            xml.endElement("lastmod")
        xml.endElement("url")
    xml.endElement("urlset")
    xml.endDocument()
    return response


@require_safe
def team_calendar(request):
    """Calendario suscribible de todos los partidos o de un equipo (?equipo=slug)."""
    from .calendar import build_calendar
    from .models import MatchPage, TeamPage

    matches = visible(MatchPage, request).select_related("team").order_by("starts_at")
    name = "BM Pozuelo · Partidos"
    slug = request.GET.get("equipo", "")
    if slug:
        team = visible(TeamPage, request).filter(slug=slug).first()
        if team is None:
            raise Http404
        matches = matches.filter(team=team)
        name = f"BM Pozuelo · {team.title}"
    return calendar_response(build_calendar(matches, request, name), "partidos-bm-pozuelo.ics")


@require_safe
def match_calendar(request, pk):
    from .calendar import build_calendar
    from .models import MatchPage

    match = get_object_or_404(visible(MatchPage, request), pk=pk)
    return calendar_response(
        build_calendar([match], request, match.title), f"partido-{match.slug}.ics"
    )


def calendar_response(body, filename):
    response = HttpResponse(body, content_type="text/calendar; charset=utf-8")
    response["Content-Disposition"] = f'inline; filename="{filename}"'
    response["Cache-Control"] = "public, max-age=900"
    return response
