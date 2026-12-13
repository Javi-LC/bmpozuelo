from django.conf import settings

from .cart import SESSION_KEY


def cart_summary(request):
    context = {"shop_demo_orders": settings.SHOP_DEMO_ORDERS, "cart_count": 0}
    # No crea la sesión: solo lee el carrito si el visitante ya tiene uno.
    if not settings.SHOP_DEMO_ORDERS or SESSION_KEY not in getattr(request, "session", {}):
        return context
    items = request.session.get(SESSION_KEY, {})
    context["cart_count"] = sum(item.get("quantity", 0) for item in items.values())
    return context
