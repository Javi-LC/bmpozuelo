from django.urls import path

from .views import done_view, request_view

app_name = "support"
urlpatterns = [
    path("hazte-socio/", request_view, {"name": "membership"}, name="membership"),
    path("hazte-socio/gracias/", done_view, {"name": "membership"}, name="membership_done"),
    path("patrocinar/", request_view, {"name": "sponsorship"}, name="sponsorship"),
    path("patrocinar/gracias/", done_view, {"name": "sponsorship"}, name="sponsorship_done"),
]
