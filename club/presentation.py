from urllib.parse import urlencode

from django.core.paginator import Paginator
from django.db.models import F, Q
from django.utils import timezone
from wagtail.models import Page, Site

from .instagram import instagram_handle
from .models import (
    POSITION_GROUPS,
    ClubSettings,
    HomePage,
    InfoPage,
    InstagramFeedPost,
    LegalPage,
    MatchPage,
    NewsPage,
    ProductPage,
    PublicRosterMember,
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
        "position_groups": POSITION_GROUPS,
    }


FEATURED_TEAM = "primer-equipo-femenino"


def featured_roster(request):
    """Jugadoras públicas con foto aprobada del primer equipo, por dorsal."""
    return (
        PublicRosterMember.objects.filter(
            page__in=visible(TeamPage, request).filter(slug=FEATURED_TEAM),
            is_public=True,
            portrait__approved_for_publication=True,
        )
        .select_related("portrait", "page")
        .order_by(F("number").asc(nulls_last=True), "pk")
    )


def homepage_context(request):
    today = timezone.localdate()
    matches = visible(MatchPage, request).select_related("team", "opponent_badge")
    teams = visible(TeamPage, request)
    site = Site.find_for_request(request)
    instagram_page = None
    instagram_items = None
    if site:
        config = ClubSettings.for_site(site)
        handle = instagram_handle(config.instagram_url)
        if handle and config.instagram_sync_reference:
            synced = (
                InstagramFeedPost.objects.filter(site=site, profile=handle, is_listed=True)
                .select_related("image")
                .order_by("-published_at", "-pk")
            )
            if synced.exists():
                instagram_items = synced
        if instagram_items is None:
            instagram_items = [post.value for post in config.instagram_posts]
        instagram_page = Paginator(instagram_items, 6).get_page(
            request.GET.get("instagram_page", 1)
        )
    challenge_keepers = (
        PublicRosterMember.objects.filter(
            page__in=teams.filter(slug="primer-equipo-femenino"),
            is_public=True,
            position__iregex=r"^(portera|portero|porter[ií]a)$",
            portrait__approved_for_publication=True,
        )
        .select_related("portrait")
        .order_by(F("number").asc(nulls_last=True), "pk")
    )
    return {
        "latest_news": visible(NewsPage, request).select_related("image").order_by(*NEWS_ORDER)[:4],
        "shop_products": visible(ProductPage, request)
        .exclude(kind=ProductPage.Kind.DONATION)
        .select_related("image")
        .order_by("path")[:4],
        "teams": home_teams(teams),
        "challenge_keepers": challenge_keepers,
        "featured_team": teams.filter(slug="primer-equipo-femenino").first(),
        "featured_roster": featured_roster(request),
        "instagram_page": instagram_page,
        "next_match": matches.filter(starts_at__date__gte=today, status="scheduled")
        .order_by("starts_at")
        .first(),
        "last_result": matches.filter(status="played").order_by("-starts_at").first(),
    }


def home_teams(teams):
    teams = teams.select_related("image").order_by("path")
    featured = teams.filter(featured=True)
    return featured if featured.exists() else teams.filter(group=TeamPage.Group.SENIOR)


def grouped_teams(teams):
    labels = dict(TeamPage.Group.choices)
    groups = {value: [] for value in labels}
    for team in teams:
        groups[team.group].append(team)
    return [(labels[value], members) for value, members in groups.items() if members]


NEWS_PER_PAGE = 9


def section_context(page, request):
    if page.section == "teams":
        teams = visible(TeamPage, request).child_of(page).select_related("image").order_by("path")
        selection = teams.filter(slug=request.GET.get("equipo", "")).first() or teams.first()
        return {
            "teams": teams,
            "team_groups": grouped_teams(teams),
            "selected_team": selection,
        }
    if page.section == "news":
        category = request.GET.get("categoria", "")
        news = (
            visible(NewsPage, request).child_of(page).select_related("image").order_by(*NEWS_ORDER)
        )
        if category in NewsPage.Category.values:
            news = news.filter(category=category)
        else:
            category = ""
        query = " ".join(request.GET.get("q", "").split())[:80]
        for word in query.split():
            news = news.filter(
                Q(title__icontains=word) | Q(summary__icontains=word) | Q(body__icontains=word)
            )
        news_page = Paginator(news, NEWS_PER_PAGE).get_page(request.GET.get("pagina", 1))
        filters = {key: value for key, value in (("categoria", category), ("q", query)) if value}
        return {
            "news": news_page.object_list,
            "news_page": news_page,
            "news_total": news_page.paginator.count,
            "news_filters": urlencode(filters),
            "news_query": query,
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
