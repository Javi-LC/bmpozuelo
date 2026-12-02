from django.db.models import F, Q
from django.utils import timezone
from wagtail.models import Page, Site

from .models import (
    ClubSettings,
    HomePage,
    InfoPage,
    LegalPage,
    MatchPage,
    NewsPage,
    SectionPage,
    SponsorPage,
    TeamPage,
)

NEWS_ORDER = (F("display_order").asc(nulls_last=True), "-published_date", "-pk")


def visible(model, request):
    site = Site.find_for_request(request)
    if site is None:
        return model.objects.none()
    pages = model.objects.live().public().descendant_of(site.root_page, inclusive=True)
    for hidden in (
        Page.objects.descendant_of(site.root_page, inclusive=True)
        .filter(live=False, numchild__gt=0)
        .values_list("path", flat=True)
    ):
        pages = pages.exclude(path__startswith=hidden)
    return pages


def site_context(request):
    # Solo se usa al renderizar HTML; no en health, estáticos o API.
    site = Site.find_for_request(request)
    if site is None:
        return {}
    pages = visible(SectionPage, request)
    info = visible(InfoPage, request)
    home = visible(HomePage, request).first()
    return {
        "club_settings": ClubSettings.for_site(site),
        "club_home": home,
        "navigation_sections": {p.section: p for p in pages},
        "club_information": info.filter(purpose="club").first(),
        "membership_information": info.filter(purpose="membership").first(),
        "shop_information": info.filter(purpose="shop").first(),
        "legal_pages": visible(LegalPage, request),
        "footer_sponsors": visible(SponsorPage, request).select_related("image").order_by("path"),
    }


def homepage_context(request):
    today = timezone.localdate()
    matches = visible(MatchPage, request).select_related("team", "opponent_badge")
    return {
        "latest_news": visible(NewsPage, request).select_related("image").order_by(*NEWS_ORDER)[:3],
        "teams": visible(TeamPage, request).select_related("image").order_by("path"),
        "next_match": matches.filter(starts_at__date__gte=today, status="scheduled")
        .order_by("starts_at")
        .first(),
        "last_result": matches.filter(status="played").order_by("-starts_at").first(),
    }


def section_context(page, request):
    if page.section == "teams":
        teams = visible(TeamPage, request).child_of(page).select_related("image").order_by("path")
        selection = teams.filter(slug=request.GET.get("equipo", "")).first() or teams.first()
        return {"teams": teams, "selected_team": selection}
    if page.section == "news":
        category = request.GET.get("categoria", "")
        news = (
            visible(NewsPage, request).child_of(page).select_related("image").order_by(*NEWS_ORDER)
        )
        if category in NewsPage.Category.values:
            news = news.filter(category=category)
        return {
            "news": news,
            "categories": NewsPage.Category.choices,
            "selected_category": category,
        }
    if page.section == "matches":
        today = timezone.localdate()
        matches = (
            visible(MatchPage, request).child_of(page).select_related("team", "opponent_badge")
        )
        team = request.GET.get("equipo", "")
        if team:
            matches = matches.filter(team__slug=team)
        results = request.GET.get("vista") == "resultados"
        if results:
            matches = matches.filter(Q(status="played") | Q(starts_at__date__lt=today)).order_by(
                "-starts_at"
            )
        else:
            matches = (
                matches.filter(starts_at__date__gte=today)
                .exclude(status="played")
                .order_by("starts_at")
            )
        return {
            "matches": matches,
            "teams": visible(TeamPage, request).order_by("path"),
            "selected_team_slug": team,
            "results_view": results,
        }
    return {}
