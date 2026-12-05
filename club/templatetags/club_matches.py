from django import template

from club.models import TeamPage
from club.presentation import visible

register = template.Library()


@register.simple_tag(takes_context=True)
def public_match_team_name(context, match):
    cache_key = "club.public_match_team_names"
    if cache_key not in context.render_context:
        context.render_context[cache_key] = {
            team_id: sponsor_name or title
            for team_id, sponsor_name, title in visible(TeamPage, context["request"]).values_list(
                "pk", "sponsor_name", "title"
            )
        }
    return context.render_context[cache_key].get(match.team_id, "Equipo del club")
