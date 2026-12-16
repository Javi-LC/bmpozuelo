from wagtail import hooks
from wagtail.admin.panels import FieldPanel, MultiFieldPanel
from wagtail.admin.viewsets.model import ModelViewSet, ModelViewSetGroup
from wagtail.permission_policies import ModelPermissionPolicy

from .models import MembershipRequest, SponsorshipRequest


class RequestPermissionPolicy(ModelPermissionPolicy):
    """Las solicitudes solo nacen en la web: el panel no permite crearlas a mano."""

    def user_has_permission(self, user, action):
        if action == "add":
            return False
        return super().user_has_permission(user, action)


def request_panels(*specific_fields):
    received = (
        *specific_fields,
        "full_name",
        "email",
        "phone",
        "message",
        "privacy_accepted_at",
        "created_at",
    )
    return [
        MultiFieldPanel(
            [FieldPanel("status"), FieldPanel("internal_notes")], heading="Seguimiento"
        ),
        MultiFieldPanel(
            [FieldPanel(name, read_only=True) for name in received], heading="Datos recibidos"
        ),
    ]


class RequestViewSet(ModelViewSet):
    inspect_view_enabled = True
    copy_view_enabled = False

    @property
    def permission_policy(self):
        return RequestPermissionPolicy(self.model)


class MembershipRequestViewSet(RequestViewSet):
    model = MembershipRequest
    icon = "user"
    menu_label = "Solicitudes de socio"
    list_display = ["full_name", "kind", "status", "created_at"]
    list_filter = ["status", "kind"]
    search_fields = ["full_name", "email", "phone"]
    list_export = ["created_at", "status", "kind", "full_name", "email", "phone", "message"]
    export_filename = "solicitudes-socios"
    panels = request_panels("kind")


class SponsorshipRequestViewSet(RequestViewSet):
    model = SponsorshipRequest
    icon = "group"
    menu_label = "Propuestas de patrocinio"
    list_display = ["company", "full_name", "interest", "status", "created_at"]
    list_filter = ["status", "interest"]
    search_fields = ["company", "full_name", "email", "phone"]
    list_export = [
        "created_at",
        "status",
        "company",
        "interest",
        "full_name",
        "email",
        "phone",
        "message",
    ]
    export_filename = "propuestas-patrocinio"
    panels = request_panels("company", "interest")


class SupportViewSetGroup(ModelViewSetGroup):
    menu_label = "Socios y patrocinio"
    menu_icon = "group"
    menu_order = 240
    items = (MembershipRequestViewSet, SponsorshipRequestViewSet)


@hooks.register("register_admin_viewset")
def register_support_viewsets():
    return SupportViewSetGroup()
