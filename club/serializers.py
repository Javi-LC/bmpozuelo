from rest_framework import serializers
from wagtail.models import Page, Site
from wagtail.rich_text import expand_db_html


class PublicRichTextField(serializers.CharField):
    def to_representation(self, value):
        return str(expand_db_html(value or ""))


class ApprovedImageField(serializers.Field):
    def to_representation(self, image):
        if not image.approved_for_publication:
            return None
        rendition = image.get_rendition("max-1600x1600|format-webp")
        return {
            "url": rendition.url,
            "width": rendition.width,
            "height": rendition.height,
            "credit": image.credit,
        }


class PublicTeamField(serializers.Field):
    def to_representation(self, team):
        # Una relación no debe revelar una página que no sea pública en este sitio.
        site = Site.find_for_request(self.context["request"])
        queryset = Page.objects.live().public().filter(pk=team.pk)
        if site:
            queryset = queryset.descendant_of(site.root_page, inclusive=True)
        if not queryset.exists() or team.get_ancestors().filter(live=False).exists():
            return None
        return {"id": team.pk, "title": team.title}


class PublicRosterField(serializers.Field):
    def to_representation(self, manager):
        return [
            {
                "name": row.name,
                "number": row.number,
                "position": row.position,
                "instagram": row.instagram_handle,
                "birth_date": row.birth_date.isoformat() if row.birth_date else None,
                "birthplace": row.birthplace,
                "country": row.country,
                "height_m": str(row.height_m) if row.height_m is not None else None,
                "weight_kg": str(row.weight_kg) if row.weight_kg is not None else None,
                "previous_club": row.previous_club,
                "portrait": ApprovedImageField().to_representation(row.portrait)
                if row.portrait
                else None,
            }
            for row in manager.filter(is_public=True).select_related("portrait")
        ]


class PublicStaffField(serializers.Field):
    def to_representation(self, manager):
        return [{"role": row.role, "name": row.name} for row in manager.filter(is_public=True)]
