from .cart import SESSION_KEY


def cart_summary(request):
    # No crea la sesión: solo lee el carrito si el visitante ya tiene uno.
    if not hasattr(request, "session") or SESSION_KEY not in request.session:
        return {"cart_count": 0}
    items = request.session.get(SESSION_KEY, {})
    return {"cart_count": sum(item.get("quantity", 0) for item in items.values())}
