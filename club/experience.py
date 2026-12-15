import os
import re
from urllib.parse import parse_qs, urlsplit

from django.shortcuts import render
from django.views.decorators.http import require_safe

from .models import ClubSettings


def youtube_id(url):
    try:
        parts = urlsplit(url)
    except ValueError:
        return ""
    if parts.scheme != "https":
        return ""
    if parts.hostname == "youtu.be":
        video = parts.path[1:]
    elif parts.hostname in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
        if parts.path == "/watch":
            video = parse_qs(parts.query).get("v", [""])[0]
        elif parts.path.startswith(("/live/", "/embed/")):
            video = parts.path.split("/")[-1]
        else:
            return ""
    else:
        return ""
    return video if re.fullmatch(r"[\w-]{11}", video, re.ASCII) else ""


@require_safe
def experience(request):
    return render(
        request,
        "club/experience.html",
        {
            "club_settings": ClubSettings.for_request(request),
            "video": youtube_id(os.getenv("EXPERIENCIA_YOUTUBE_URL", "")),
            "overlay": request.GET.get("marcador") == "1",
        },
    )
