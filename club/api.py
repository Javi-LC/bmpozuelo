from rest_framework.renderers import JSONRenderer
from wagtail.api.v2.router import WagtailAPIRouter
from wagtail.api.v2.views import PagesAPIViewSet


class PublicPagesAPIViewSet(PagesAPIViewSet):
    """API de lectura, siempre pública aunque el navegador tenga una sesión editorial."""

    authentication_classes = []
    renderer_classes = [JSONRenderer]
    http_method_names = ["get", "head", "options"]

    def get_base_queryset(self):
        # El núcleo puede admitir restricciones desbloqueadas por una sesión de contraseña.
        # Este contrato público las excluye siempre, incluso con sesión de administrador.
        return super().get_base_queryset().public()


api_router = WagtailAPIRouter("wagtailapi")
api_router.register_endpoint("pages", PublicPagesAPIViewSet)
# No se registran endpoints de imágenes originales, documentos, usuarios ni administración.
