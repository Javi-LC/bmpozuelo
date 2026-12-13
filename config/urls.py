from django.http import JsonResponse
from django.urls import include, path
from django.views.decorators.http import require_safe
from wagtail import urls as wagtail_urls
from wagtail.admin import urls as wagtailadmin_urls

from club.api import api_router
from club.views import club_metadata, public_image, readiness, robots_txt, sitemap_xml


@require_safe
def health(request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("robots.txt", robots_txt, name="robots_txt"),
    path("sitemap.xml", sitemap_xml, name="sitemap_xml"),
    path("api/v2/club/", club_metadata, name="club_metadata"),
    path("api/v2/", api_router.urls),
    path("health/live/", health, name="health_live"),
    path("health/ready/", readiness, name="health_ready"),
    path("media/images/<path:file_path>", public_image, name="public_image"),
    path("admin/", include(wagtailadmin_urls)),
    path("carrito/", include("shop.urls")),
]
urlpatterns += [path("", include(wagtail_urls))]
