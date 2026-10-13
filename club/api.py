from rest_framework.renderers import JSONRenderer
from wagtail.api.v2.router import WagtailAPIRouter
from wagtail.api.v2.utils import BadRequestError
from wagtail.api.v2.views import PagesAPIViewSet
from wagtail.models import Page, Site


class PublicPagesAPIViewSet(PagesAPIViewSet):
    """API de lectura, siempre pública aunque el navegador tenga una sesión editorial."""

    authentication_classes = []
    renderer_classes = [JSONRenderer]
    http_method_names = ["get", "head", "options"]

    def get_base_queryset(self):
        if "site" in self.request.GET:
            raise BadRequestError("Esta API solo sirve el sitio del dominio solicitado.")
        # El núcleo puede admitir restricciones desbloqueadas por una sesión de contraseña.
        # Este contrato público las excluye siempre, incluso con sesión de administrador.
        queryset = super().get_base_queryset().public()
        site = Site.find_for_request(self.request)
        if site:
            # Wagtail filtra live en cada página, pero un hijo live puede conservarse al
            # retirar una sección. La API debe seguir la misma visibilidad que la web.
            hidden_paths = (
                Page.objects.descendant_of(site.root_page, inclusive=True)
                .filter(live=False, numchild__gt=0)
                .values_list("path", flat=True)
            )
            for path in hidden_paths:
                queryset = queryset.exclude(path__startswith=path)
        return queryset


api_router = WagtailAPIRouter("wagtailapi")
api_router.register_endpoint("pages", PublicPagesAPIViewSet)
# No se registran endpoints de imágenes originales, documentos, usuarios ni administración.
