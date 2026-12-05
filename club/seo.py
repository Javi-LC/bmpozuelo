import json
from urllib.parse import urlsplit

from django.conf import settings
from django.utils.html import strip_tags
from wagtail.models import Page

from .models import (
    HomePage,
    InfoPage,
    MatchPage,
    NewsPage,
    ProductPage,
    PublicImage,
    SectionPage,
    SponsorPage,
    TeamPage,
)
from .presentation import visible


def canonical_url(page, request):
    url = page.get_full_url(request=request)
    if not url:
        return ""
    origin = settings.SITE_URL.rstrip("/")
    path = urlsplit(url).path or "/"
    return f"{origin}{path}"


def approved_image_url(image, request):
    if not isinstance(image, PublicImage) or not image.approved_for_publication:
        return ""
    rendition = image.get_rendition("max-1200x1200|format-webp")
    return request.build_absolute_uri(rendition.url)


def page_image(page, request):
    if isinstance(page, HomePage):
        return approved_image_url(page.hero_image, request)
    if isinstance(page, (NewsPage, TeamPage, MatchPage, SponsorPage, ProductPage)):
        return approved_image_url(page.image, request)
    return ""


def page_description(page):
    if not isinstance(page, Page):
        return ""
    text = page.search_description
    if not text:
        text = getattr(page, "summary", "") or getattr(page, "introduction", "")
    if not text and isinstance(page, InfoPage):
        text = strip_tags(page.body)
    if not text:
        text = page.title
    return " ".join(strip_tags(text).split())[:320]


def metadata_for(page, club_settings, request):
    indexable = isinstance(page, Page) and visible(Page, request).filter(pk=page.pk).exists()
    description = page_description(page)
    title = (page.seo_title or page.title) if isinstance(page, Page) else "Página no encontrada"
    image_url = page_image(page, request) if indexable else ""
    open_graph_type = "article" if isinstance(page, NewsPage) else "website"
    if isinstance(page, MatchPage):
        open_graph_type = "article"
    return {
        "canonical_url": canonical_url(page, request) if indexable else "",
        "title": title,
        "description": description,
        "image_url": image_url,
        "open_graph_type": open_graph_type,
        "site_name": club_settings.club_name or "BM Pozuelo",
        "indexable": indexable,
    }


def organization_schema(club_settings, request):
    schema = {
        "@type": "SportsOrganization",
        "@id": f"{settings.SITE_URL.rstrip('/')}/#organization",
        "name": club_settings.club_name,
        "sport": "Handball",
        "url": settings.SITE_URL.rstrip("/") + "/",
    }
    if club_settings.legal_name:
        schema["legalName"] = club_settings.legal_name
    if club_settings.contact_email:
        schema["email"] = club_settings.contact_email
    same_as = [
        value
        for value in (
            club_settings.instagram_url,
            club_settings.twitter_url,
            club_settings.youtube_url,
        )
        if value
    ]
    if same_as:
        schema["sameAs"] = same_as
    crest = approved_image_url(club_settings.crest, request)
    if crest:
        schema["logo"] = crest
    return schema


def structured_page_schema(page, club_settings, request):
    url = canonical_url(page, request)
    metadata = metadata_for(page, club_settings, request)
    description = metadata["description"]
    image = metadata["image_url"]

    if isinstance(page, NewsPage):
        article = {
            "@type": "NewsArticle",
            "headline": page.title,
            "description": description,
            "datePublished": page.published_date.isoformat(),
            "mainEntityOfPage": url,
            "publisher": {"@id": f"{settings.SITE_URL.rstrip('/')}/#organization"},
        }
        if image:
            article["image"] = image
        return article

    if isinstance(page, MatchPage):
        team = visible(TeamPage, request).filter(pk=page.team_id).first()
        if team is None:
            return {"@type": "WebPage", "name": page.title, "url": url}
        club_team = {"@type": "SportsTeam", "name": team.title}
        opponent = {"@type": "SportsTeam", "name": page.opponent}
        home_team, away_team = (club_team, opponent) if page.home_game else (opponent, club_team)
        event = {
            "@type": "SportsEvent",
            "name": page.title,
            "url": url,
            "eventStatus": {
                "scheduled": "https://schema.org/EventScheduled",
                "played": "https://schema.org/EventCompleted",
                "postponed": "https://schema.org/EventPostponed",
                "cancelled": "https://schema.org/EventCancelled",
            }[page.status],
            "homeTeam": home_team,
            "awayTeam": away_team,
            "location": {"@type": "Place", "name": page.venue},
        }
        event["startDate"] = (
            page.starts_at.isoformat() if page.time_confirmed else page.starts_at.date().isoformat()
        )
        if page.competition:
            event["description"] = page.competition
        if image:
            event["image"] = image
        return event

    if isinstance(page, TeamPage):
        team_description = " · ".join(
            value for value in (page.category, page.season, page.competition, description) if value
        )
        team = {
            "@type": "SportsTeam",
            "name": page.title,
            "sport": "Handball",
            "description": team_description,
            "url": url,
        }
        if image:
            team["image"] = image
        return team

    if isinstance(page, ProductPage):
        product = {
            "@type": "Product",
            "name": page.title,
            "description": description,
            "url": url,
        }
        if image:
            product["image"] = image
        return product

    if isinstance(page, SponsorPage):
        return {"@type": "Organization", "name": page.title, "url": url}

    if isinstance(page, SectionPage):
        return {
            "@type": "CollectionPage",
            "name": page.title,
            "description": description,
            "url": url,
        }

    return {"@type": "WebPage", "name": page.title, "description": description, "url": url}


def json_ld(page, club_settings, request):
    if not isinstance(page, Page) or not visible(Page, request).filter(pk=page.pk).exists():
        return ""
    graph = [
        organization_schema(club_settings, request),
        structured_page_schema(page, club_settings, request),
    ]
    encoded = json.dumps(
        {"@context": "https://schema.org", "@graph": graph},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    # Prevent a CMS title or description from closing the script element.
    return (
        encoded.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )
