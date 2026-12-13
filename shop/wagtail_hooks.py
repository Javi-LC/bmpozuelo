from wagtail import hooks
from wagtail.admin.panels import FieldPanel, MultiFieldPanel, Panel
from wagtail.admin.viewsets.model import ModelViewSet
from wagtail.permission_policies import ModelPermissionPolicy

from .models import Order


class OrderSummaryPanel(Panel):
    class BoundPanel(Panel.BoundPanel):
        template_name = "shop/admin/order_summary.html"

        def get_context_data(self, parent_context=None):
            context = super().get_context_data(parent_context)
            context["order"] = self.instance
            context["lines"] = self.instance.lines.all() if self.instance.pk else []
            return context


class OrderPermissionPolicy(ModelPermissionPolicy):
    """Los pedidos solo nacen en la web: el panel no permite crearlos a mano."""

    def user_has_permission(self, user, action):
        if action == "add":
            return False
        return super().user_has_permission(user, action)


READ_ONLY = (
    "reference",
    "full_name",
    "email",
    "phone",
    "delivery",
    "address",
    "city",
    "postal_code",
    "province",
    "is_member",
    "member_number",
    "customer_notes",
    "total",
    "payment_provider",
    "payment_reference",
    "paid_at",
    "created_at",
)


class OrderViewSet(ModelViewSet):
    model = Order
    icon = "tag"
    menu_label = "Pedidos"
    menu_order = 250
    add_to_admin_menu = True
    url_prefix = "pedidos"
    list_display = ["reference", "full_name", "status", "delivery", "total", "created_at"]
    list_filter = ["status", "delivery", "is_member"]
    search_fields = ["reference", "full_name", "email", "phone"]
    list_export = [
        "reference",
        "created_at",
        "status",
        "full_name",
        "email",
        "phone",
        "delivery",
        "address",
        "city",
        "postal_code",
        "province",
        "is_member",
        "member_number",
        "subtotal",
        "shipping_cost",
        "total",
        "payment_reference",
    ]
    export_filename = "pedidos-tienda"
    inspect_view_enabled = True
    copy_view_enabled = False
    panels = [
        MultiFieldPanel(
            [FieldPanel("status"), FieldPanel("internal_notes")], heading="Gestión del pedido"
        ),
        OrderSummaryPanel(heading="Productos"),
        MultiFieldPanel(
            [FieldPanel(name, read_only=True) for name in READ_ONLY], heading="Datos del pedido"
        ),
    ]

    @property
    def permission_policy(self):
        return OrderPermissionPolicy(self.model)


order_viewset = OrderViewSet("pedidos")


@hooks.register("register_admin_viewset")
def register_order_viewset():
    return order_viewset
