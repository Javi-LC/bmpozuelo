from django import template
from django.utils.safestring import mark_safe

from club.seo import json_ld as build_json_ld
from club.seo import metadata_for

register = template.Library()


@register.simple_tag
def club_metadata(page, club_settings, request):
    return metadata_for(page, club_settings, request)


@register.simple_tag
def json_ld(page, club_settings, request):
    data = build_json_ld(page, club_settings, request)
    return mark_safe(f'<script type="application/ld+json">{data}</script>')
