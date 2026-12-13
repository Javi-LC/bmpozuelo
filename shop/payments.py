"""Pasarela de pago intercambiable.

La web usa por ahora una pasarela simulada: no se cobra dinero real ni se piden datos de
tarjeta. Para conectar un TPV real (por ejemplo Redsys por redirección) se implementa otra
clase con la misma interfaz y se selecciona con el ajuste SHOP_PAYMENT_GATEWAY.
"""

import secrets

from django.conf import settings
from django.core import signing
from django.urls import reverse

TOKEN_SALT = "shop.order"
TOKEN_MAX_AGE = 60 * 60 * 24 * 30


def order_token(order):
    return signing.dumps(order.reference, salt=TOKEN_SALT)


def order_from_token(token, queryset):
    try:
        reference = signing.loads(token, salt=TOKEN_SALT, max_age=TOKEN_MAX_AGE)
    except signing.BadSignature:
        return None
    return queryset.filter(reference=reference).first()


class SimulatedGateway:
    name = "simulada"
    label = "Pasarela de pruebas (sin cobro real)"

    def start_url(self, order):
        return reverse("shop:gateway", args=[order_token(order)])

    def new_payment_reference(self):
        return "SIM-" + secrets.token_hex(6).upper()


GATEWAYS = {SimulatedGateway.name: SimulatedGateway}


def get_gateway():
    return GATEWAYS[getattr(settings, "SHOP_PAYMENT_GATEWAY", SimulatedGateway.name)]()
