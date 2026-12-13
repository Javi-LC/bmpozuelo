"""Carrito en sesión. Solo guarda identificadores y elecciones; los precios se calculan siempre
en el servidor a partir de los productos publicados."""

from dataclasses import dataclass
from decimal import Decimal

from club.models import ProductPage, ProductVariant
from club.presentation import visible

SESSION_KEY = "cart"
MEMBER_KEY = "cart_member"
MAX_QUANTITY = 10
MAX_LINES = 30


@dataclass
class CartLine:
    key: str
    product: ProductPage
    variant: ProductVariant | None
    personalization_name: str
    personalization_number: int | None
    quantity: int
    unit_price: Decimal
    extra: Decimal

    @property
    def total(self):
        return (self.unit_price + self.extra) * self.quantity

    @property
    def personalized(self):
        return bool(self.personalization_name or self.personalization_number is not None)


def line_key(product_id, variant_id, name, number, amount=None):
    return "|".join(str(part or "") for part in (product_id, variant_id, name, number, amount))


class Cart:
    def __init__(self, request):
        self.request = request
        self.session = request.session

    @property
    def raw(self):
        return self.session.get(SESSION_KEY, {})

    @property
    def member(self):
        return bool(self.session.get(MEMBER_KEY))

    def set_member(self, value):
        self.session[MEMBER_KEY] = bool(value)

    def add(self, product, variant=None, quantity=1, name="", number=None, amount=None):
        items = dict(self.raw)
        key = line_key(product.pk, variant.pk if variant else None, name, number, amount)
        if key not in items and len(items) >= MAX_LINES:
            return False
        current = items.get(key, {}).get("quantity", 0)
        items[key] = {
            "product": product.pk,
            "variant": variant.pk if variant else None,
            "name": name,
            "number": number,
            "amount": str(amount) if amount is not None else None,
            "quantity": min(current + quantity, MAX_QUANTITY),
        }
        self.session[SESSION_KEY] = items
        return True

    def update(self, key, quantity):
        items = dict(self.raw)
        if key not in items:
            return
        if quantity <= 0:
            del items[key]
        else:
            items[key]["quantity"] = min(quantity, MAX_QUANTITY)
        self.session[SESSION_KEY] = items

    def clear(self):
        self.session.pop(SESSION_KEY, None)
        self.session.pop(MEMBER_KEY, None)

    def count(self):
        return sum(item.get("quantity", 0) for item in self.raw.values())

    def lines(self):
        """Líneas válidas. Descarta productos retirados, sin precio o tallas agotadas."""
        raw = self.raw
        if not raw:
            return []
        products = {
            page.pk: page
            for page in visible(ProductPage, self.request).filter(
                pk__in={item["product"] for item in raw.values()}
            )
        }
        lines = []
        for key, item in raw.items():
            product = products.get(item["product"])
            if product is None or not product.purchasable:
                continue
            variant = None
            if item.get("variant"):
                variant = product.variants.filter(pk=item["variant"]).first()
                if variant is None or not variant.in_stock:
                    continue
            elif product.variants.exists():
                continue
            if product.kind == ProductPage.Kind.DONATION:
                try:
                    unit = Decimal(item.get("amount") or "0")
                except ArithmeticError:
                    continue
                if unit < product.minimum_amount:
                    continue
            else:
                unit = product.unit_price(member=self.member)
            extra = Decimal("0.00")
            if item.get("name") or item.get("number") is not None:
                if product.personalization_price is None:
                    continue
                extra = product.personalization_price
            lines.append(
                CartLine(
                    key=key,
                    product=product,
                    variant=variant,
                    personalization_name=item.get("name") or "",
                    personalization_number=item.get("number"),
                    quantity=max(1, min(int(item.get("quantity", 1)), MAX_QUANTITY)),
                    unit_price=unit,
                    extra=extra,
                )
            )
        return lines

    @staticmethod
    def needs_delivery(lines):
        return any(line.product.kind == ProductPage.Kind.PHYSICAL for line in lines)

    @staticmethod
    def subtotal(lines):
        return sum((line.total for line in lines), Decimal("0.00"))
