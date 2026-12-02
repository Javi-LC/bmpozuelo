from django.urls import reverse
from wagtail import hooks
from wagtail.admin.ui.components import Component
from wagtail.models import Site

from .models import HomePage, InfoPage, NewsPage, ProductPage, SectionPage


class ClubShortcuts(Component):
    template_name = "club/admin/shortcuts.html"
    order = 20

    def __init__(self, links):
        self.links = links

    def get_context_data(self, parent_context):
        return {"links": self.links}


@hooks.register("construct_homepage_panels")
def add_club_shortcuts(request, panels):
    site = Site.find_for_request(request)
    if site is None or not isinstance(home := site.root_page.specific, HomePage):
        return

    links = []
    if home.permissions_for_user(request.user).can_edit():
        links.append(("Editar portada", reverse("wagtailadmin_pages:edit", args=[home.pk])))

    sections = {page.section: page for page in SectionPage.objects.child_of(home)}
    shop = InfoPage.objects.child_of(home).filter(purpose=InfoPage.Purpose.SHOP).first()
    for page, model, action, label in (
        (sections.get(SectionPage.Section.NEWS), NewsPage, "Nueva noticia", "Noticias"),
        (shop, ProductPage, "Nuevo producto", "Catálogo"),
        (sections.get(SectionPage.Section.TEAMS), None, "", "Equipos"),
        (sections.get(SectionPage.Section.MATCHES), None, "", "Partidos"),
        (sections.get(SectionPage.Section.SPONSORS), None, "", "Patrocinadores"),
    ):
        if page is None:
            continue
        permissions = page.permissions_for_user(request.user)
        if permissions.can_edit() or permissions.can_add_subpage():
            links.append((label, reverse("wagtailadmin_explore", args=[page.pk])))
        if model and permissions.can_add_subpage() and model.can_create_at(page):
            links.append(
                (
                    action,
                    reverse(
                        "wagtailadmin_pages:add", args=["club", model._meta.model_name, page.pk]
                    ),
                )
            )
    if links:
        panels.append(ClubShortcuts(links))
