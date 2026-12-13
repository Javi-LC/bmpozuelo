import json
import re
from io import BytesIO
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from PIL import Image, ImageOps, UnidentifiedImageError
from wagtail.models import Collection

from .models import InstagramFeedPost, PublicImage

PROFILE_URL = re.compile(r"https://(?:www\.)?instagram\.com/([\w.]{1,30})/?", re.ASCII)
POST_URL = re.compile(
    r"https://(?:www\.)?instagram\.com/(?:[A-Za-z0-9._]+/)?(p|reel)/([A-Za-z0-9_-]+)/?"
)
MEDIA_FIELDS = "id,media_type,media_url,thumbnail_url,permalink,timestamp"
MAX_BYTES = 10 * 1024 * 1024


class InstagramSyncError(Exception):
    pass


def instagram_handle(url):
    match = PROFILE_URL.fullmatch(url)
    return match[1].lower() if match else None


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def download(url, token=None):
    request = Request(url, headers={"Authorization": f"Bearer {token}"} if token else {})
    try:
        with build_opener(NoRedirect()).open(request, timeout=16) as response:
            data = response.read(MAX_BYTES + 1)
    except (OSError, URLError) as exc:
        if token:
            raise InstagramSyncError("No se pudo consultar la API de Instagram.") from None
        raise InstagramSyncError("No se pudo descargar una miniatura.") from exc
    if len(data) > MAX_BYTES:
        raise InstagramSyncError("Instagram devolvió un archivo demasiado grande.")
    return data


class InstagramClient:
    def __init__(self, token, version):
        if not re.fullmatch(r"v\d+\.\d+", version):
            raise InstagramSyncError("La versión de la API de Instagram es incorrecta.")
        self.base = f"https://graph.instagram.com/{version}"
        self.token = token

    def get(self, edge, **fields):
        endpoint = f"{self.base}/{edge}?{urlencode(fields)}"
        try:
            result = json.loads(download(endpoint, self.token))
        except ValueError:
            raise InstagramSyncError("Instagram devolvió una respuesta inválida.") from None
        if not isinstance(result, dict) or result.get("error"):
            raise InstagramSyncError("Instagram rechazó la consulta.")
        return result

    def posts(self, profile):
        account = self.get("me", fields="username")
        if str(account.get("username", "")).lower() != profile:
            raise InstagramSyncError("El token no pertenece al perfil configurado en Wagtail.")
        params = {"fields": MEDIA_FIELDS, "limit": 50}
        cursors = set()
        while True:
            page = self.get("me/media", **params)
            rows = page.get("data")
            if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
                raise InstagramSyncError("Instagram no devolvió una lista de publicaciones.")
            yield from rows
            paging = page.get("paging") or {}
            if not paging.get("next"):
                return
            cursor = (paging.get("cursors") or {}).get("after")
            if not isinstance(cursor, str) or not cursor or cursor in cursors:
                raise InstagramSyncError("Instagram devolvió una paginación incompleta.")
            cursors.add(cursor)
            params["after"] = cursor


def thumbnail(row):
    source = row.get("thumbnail_url") if row.get("media_type") == "VIDEO" else row.get("media_url")
    if not isinstance(source, str):
        return None
    url = urlsplit(source)
    host = url.hostname or ""
    if (
        url.scheme != "https"
        or url.netloc != host
        or not host.endswith((".cdninstagram.com", ".fbcdn.net"))
    ):
        return None
    try:
        with Image.open(BytesIO(download(source))) as original:
            if original.width * original.height > 36_000_000:
                return None
            picture = ImageOps.exif_transpose(original).convert("RGB")
            picture.thumbnail((900, 900), Image.Resampling.LANCZOS)
            output = BytesIO()
            picture.save(output, "WEBP", quality=83)
            return output.getvalue()
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError, InstagramSyncError):
        return None


def sync_instagram(config, client):
    profile = instagram_handle(config.instagram_url)
    reference = config.instagram_sync_reference.strip()
    if not profile or not reference:
        raise InstagramSyncError("Configura el perfil y su referencia de autorización en Wagtail.")

    started = timezone.now()
    known = InstagramFeedPost.objects.filter(site=config.site, profile=profile)
    missing_photos = 0
    count = 0
    for row in client.posts(profile):
        remote_id = str(row.get("id", ""))
        match = POST_URL.fullmatch(str(row.get("permalink", "")))
        try:
            published = parse_datetime(str(row.get("timestamp", "")))
        except ValueError:
            published = None
        if not re.fullmatch(r"\d{1,40}", remote_id) or not match or not published:
            raise InstagramSyncError("No se pudieron validar los datos de una publicación.")
        if timezone.is_naive(published):
            raise InstagramSyncError("Instagram devolvió una fecha sin zona horaria.")
        link = f"https://www.instagram.com/{match[1]}/{match[2]}/"
        # A previously withdrawn image stays withdrawn even if the post is still listed.
        has_image = known.filter(remote_id=remote_id, image__isnull=False).exists()
        data = None if has_image else thumbnail(row)
        with transaction.atomic():
            post, _ = InstagramFeedPost.objects.select_for_update().get_or_create(
                site=config.site,
                remote_id=remote_id,
                defaults={
                    "profile": profile,
                    "url": link,
                    "published_at": published,
                    "seen_at": started,
                },
            )
            if post.seen_at > started:
                continue
            post.profile, post.url, post.published_at = profile, link, published
            post.seen_at, post.is_listed = started, True
            if post.image_id is None and data:
                post.image = PublicImage.objects.create(
                    title=f"Instagram · {profile} · {match[2]}",
                    credit=f"Instagram · @{profile}",
                    rights_reference=reference,
                    approved_for_publication=True,
                    collection=Collection.get_first_root_node(),
                    file=ContentFile(data, name=f"instagram-{remote_id}.webp"),
                )
            post.save()
            missing_photos += post.image_id is None
            count += 1

    # Only retire missing rows after a successful traversal of the whole feed.
    with transaction.atomic():
        removed = list(known.select_for_update().filter(is_listed=True, seen_at__lt=started))
        PublicImage.objects.filter(pk__in=[post.image_id for post in removed]).update(
            approved_for_publication=False
        )
        known.filter(pk__in=[post.pk for post in removed]).update(is_listed=False)
    return count, missing_photos


PREVIEW_URL = "https://www.instagram.com/{kind}/{code}/media/?size=l"


def preview_source(post_url):
    """Dirección de la imagen original de una publicación pública, sin seguir redirecciones."""
    match = POST_URL.fullmatch(str(post_url).split("?")[0].split("#")[0])
    if not match:
        return None
    request = Request(
        PREVIEW_URL.format(kind=match[1], code=match[2]), headers={"User-Agent": "Mozilla/5.0"}
    )
    try:
        with build_opener(NoRedirect()).open(request, timeout=12):
            return None
    except HTTPError as exc:
        if exc.code in (301, 302, 303, 307, 308):
            return exc.headers.get("Location")
        return None
    except (OSError, URLError):
        return None


def public_preview(post_url, profile, reference):
    """Descarga la foto de una publicación del club y la guarda como imagen pública local."""
    source = preview_source(post_url)
    data = thumbnail({"media_type": "IMAGE", "media_url": source}) if source else None
    if not data:
        return None
    code = POST_URL.fullmatch(str(post_url).split("?")[0].split("#")[0])[2]
    return PublicImage.objects.create(
        title=f"Instagram · {profile} · {code}",
        credit=f"Instagram · @{profile}",
        rights_reference=reference,
        approved_for_publication=True,
        collection=Collection.get_first_root_node(),
        file=ContentFile(data, name=f"instagram-{code}.webp"),
    )


def attach_previews(config):
    """Añade la foto a las publicaciones manuales que aún no tienen. Devuelve cuántas añadió."""
    if not getattr(settings, "INSTAGRAM_PREVIEWS", True):
        return 0
    profile = instagram_handle(config.instagram_url) or "instagram"
    reference = config.instagram_sync_reference.strip() or f"Instagram @{profile} (selección)"
    added = 0
    for block in config.instagram_posts:
        if block.value.get("image") or not block.value.get("url"):
            continue
        image = public_preview(block.value["url"], profile, reference)
        if image:
            block.value["image"] = image
            added += 1
    return added
