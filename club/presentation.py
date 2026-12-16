from urllib.parse import urlencode

from django.core.paginator import Paginator
from django.db.models import Case, F, Q, When
from django.urls import reverse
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
    PublicImage,
    PublicRosterMember,
    SectionPage,
    SponsorPage,
    TeamPage,
)

NEWS_ORDER = (F("display_order").asc(nulls_last=True), "-published_date", "-pk")
HOME_NEWS_LIMIT = 4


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
    club_settings = ClubSettings.for_site(site)
    return {
        "club_settings": club_settings,
        "membership_href": club_settings.membership_url or reverse("support:membership"),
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
PRIMARY_TEAMS = (FEATURED_TEAM, "primer-equipo-masculino")
ACADEMY_SLUG = "cantera-y-escuela"
SHOP_SHOWCASE = {
    "camiseta-primera-roja": ("ASSETS-20261014-product-primera-roja", "red"),
    "camiseta-primera-blanca": ("ASSETS-20261014-product-primera-blanca", "white"),
    "sudadera-oficial": ("ASSETS-20261014-product-sudadera", "black"),
}


def featured_roster(request):
    """Jugadoras públicas con foto aprobada del primer equipo, por dorsal."""
    team = visible(TeamPage, request).filter(slug=FEATURED_TEAM).first()
    if team is None:
        return PublicRosterMember.objects.none()
    return (
        team.public_roster.filter(portrait__approved_for_publication=True)
        .select_related("portrait", "page")
        .order_by(F("number").asc(nulls_last=True), "pk")
    )


def homepage_context(request):
    today = timezone.localdate()
    matches = visible(MatchPage, request).select_related("team", "opponent_badge", "image")
    upcoming_matches = list(
        matches.filter(starts_at__date__gte=today, status=MatchPage.Status.SCHEDULED).order_by(
            "starts_at", "pk"
        )[:3]
    )
    past_matches = matches.filter(
        Q(status=MatchPage.Status.PLAYED)
        | Q(status=MatchPage.Status.SCHEDULED, starts_at__date__lt=today)
    ).order_by("-starts_at", "-pk")
    last_result = past_matches.filter(status=MatchPage.Status.PLAYED).first()
    featured_match = last_result or past_matches.first()
    previous_matches = past_matches.exclude(pk=featured_match.pk)[:2] if featured_match else []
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
    roster = featured_roster(request)
    challenge_keepers = roster.filter(position__iregex=r"^(portera|portero|porter[ií]a)$")
    front_teams, academy = homepage_team_cards(teams, roster)
    news = visible(NewsPage, request).select_related("image").order_by(*NEWS_ORDER)
    home_news = list(news[: 2 * HOME_NEWS_LIMIT])
    latest_news = home_news[:HOME_NEWS_LIMIT]
    category = request.GET.get("categoria", "")
    if category not in NewsPage.Category.values:
        category = ""
    if category:
        news_cards = list(news.filter(category=category)[: HOME_NEWS_LIMIT + 1])
        has_more_news = len(news_cards) > HOME_NEWS_LIMIT
    else:
        # Show additional stories first and fill the row when the archive is small.
        news_cards = home_news[HOME_NEWS_LIMIT:] + latest_news
        has_more_news = len(home_news) > HOME_NEWS_LIMIT
    return {
        "front_action_photo": PublicImage.objects.filter(
            rights_reference="ASSETS-20261014-club-lanzamiento", approved_for_publication=True
        ).first(),
        "latest_news": latest_news,
        "front_news_cards": news_cards[:HOME_NEWS_LIMIT],
        "front_news_has_more": has_more_news,
        "front_news_category": category,
        "front_news_categories": [
            (value, "Escuela" if value == NewsPage.Category.ACADEMY else label)
            for value, label in NewsPage.Category.choices
        ],
        "shop_showcase": homepage_shop_showcase(request),
        "teams": home_teams(teams).exclude(slug__in=(*PRIMARY_TEAMS, ACADEMY_SLUG)),
        "front_teams": front_teams,
        "front_academy": academy,
        "challenge_keepers": challenge_keepers,
        "featured_team": teams.filter(slug="primer-equipo-femenino").first(),
        "featured_roster": roster,
        "instagram_page": instagram_page,
        "next_match": upcoming_matches[0] if upcoming_matches else None,
        "upcoming_matches": upcoming_matches,
        "featured_match": featured_match,
        "previous_matches": previous_matches,
        "matchday_photo": PublicImage.objects.filter(
            rights_reference="ASSETS-20261014-club-aficion", approved_for_publication=True
        ).first(),
    }


def homepage_shop_showcase(request):
    priority = Case(
        *(When(slug=slug, then=index) for index, slug in enumerate(SHOP_SHOWCASE)),
        default=len(SHOP_SHOWCASE),
    )
    products = (
        visible(ProductPage, request)
        .filter(kind=ProductPage.Kind.PHYSICAL, image__approved_for_publication=True)
        .select_related("image")
        .order_by(priority, "path")[:3]
    )
    cards = []
    for product in products:
        reference, crop = SHOP_SHOWCASE.get(product.slug, ("", ""))
        cards.append(
            {
                "product": product,
                "crop": crop if product.image.rights_reference == reference else "",
            }
        )
    return cards


def homepage_team_cards(teams, roster):
    pages = {
        team.slug: team
        for team in teams.filter(slug__in=(*PRIMARY_TEAMS, ACADEMY_SLUG)).select_related("image")
    }
    portraits = {
        image.rights_reference: image
        for image in PublicImage.objects.filter(
            approved_for_publication=True,
            rights_reference__in=(
                "INSTAGRAM-BMPOZUELO-DgZqTYHooHI",
                "ASSETS-20261014-club-campus",
            ),
        ).order_by("-pk")
    }
    player = roster.filter(portrait__rights_reference="ASSETS-20261014-player-7").first()
    media = (
        (player.portrait if player else None, "women"),
        (portraits.get("INSTAGRAM-BMPOZUELO-DgZqTYHooHI"), "men"),
    )
    cards = []
    for slug, (portrait, crop) in zip(PRIMARY_TEAMS, media, strict=True):
        if team := pages.get(slug):
            cards.append(
                {
                    "page": team,
                    "title": team.title,
                    "image": portrait or team.image,
                    "crop": crop if portrait else "",
                    "cta": "Ver plantilla" if team.public_roster.exists() else "Ver equipo",
                }
            )
    academy = {
        "page": pages.get(ACADEMY_SLUG),
        "title": "Cantera y escuela",
        "image": portraits.get("ASSETS-20261014-club-campus"),
        "crop": "group",
        "cta": "Conocer equipos",
    }
    return cards, academy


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
