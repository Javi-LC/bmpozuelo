from django.urls import path

from . import views

app_name = "shop"

urlpatterns = [
    path("", views.cart_view, name="cart"),
    path("pedido/", views.checkout_view, name="checkout"),
    path("pago/<str:token>/", views.gateway_view, name="gateway"),
    path("pedido/<str:token>/", views.order_view, name="order"),
]
