from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import F
from django.http import Http404
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from wagtail.models import Site

from club.models import ClubSettings, ProductVariant

from .cart import Cart
from .forms import CheckoutForm
from .models import Order, OrderLine, ShopSettings
from .payments import get_gateway, order_from_token, order_token


def shop_settings(request):
    site = Site.find_for_request(request)
    if site is None:
        raise Http404
    return site, ShopSettings.for_site(site)


@require_http_methods(["GET", "POST"])
@never_cache
def cart_view(request):
    if not settings.SHOP_DEMO_ORDERS:
        raise Http404
    cart = Cart(request)
    if request.method == "POST":
        if "member" in request.POST:
            cart.set_member(request.POST.get("member") == "1")
        for key in request.POST.getlist("key"):
            try:
                quantity = int(request.POST.get(f"quantity-{key}", "1"))
            except ValueError:
                continue
            if request.POST.get("remove") == key:
                quantity = 0
            cart.update(key, quantity)
        return redirect("shop:cart")
    lines = cart.lines()
    _, shop = shop_settings(request)
    return render(
        request,
        "shop/cart.html",
        {
            "lines": lines,
            "subtotal": Cart.subtotal(lines),
            "member": cart.member,
            "needs_delivery": Cart.needs_delivery(lines),
            "shop": shop,
        },
    )


@require_http_methods(["GET", "POST"])
@never_cache
def checkout_view(request):
    if not settings.SHOP_DEMO_ORDERS:
        raise Http404
    cart = Cart(request)
    lines = cart.lines()
    site, shop = shop_settings(request)
    if not lines:
        return redirect("shop:cart")
    if not shop.enabled:
        messages.info(request, "La tienda no acepta pedidos en este momento.")
        return redirect("shop:cart")
    needs_delivery = Cart.needs_delivery(lines)
    subtotal = Cart.subtotal(lines)
    form = CheckoutForm(
        request.POST or None, needs_delivery=needs_delivery, member=cart.member, shop=shop
    )
    if request.method == "POST" and form.is_valid():
        shipping = (
            shop.shipping_for(subtotal)
            if form.cleaned_data["delivery"] == Order.Delivery.SHIPPING
            else 0
        )
        gateway = get_gateway()
        with transaction.atomic():
            order = form.save(commit=False)
            order.site = site
            order.delivery = form.cleaned_data["delivery"]
            order.is_member = cart.member
            order.subtotal = subtotal
            order.shipping_cost = shipping
            order.total = subtotal + shipping
            order.payment_provider = gateway.name
            order.privacy_accepted_at = timezone.now()
            order.save()
            OrderLine.objects.bulk_create(
                OrderLine(
                    order=order,
                    product=line.product,
                    variant=line.variant,
                    title=line.product.title,
                    kind=line.product.kind,
                    variant_label=line.variant.label if line.variant else "",
                    personalization_name=line.personalization_name,
                    personalization_number=line.personalization_number,
                    unit_price=line.unit_price + line.extra,
                    quantity=line.quantity,
                    line_total=line.total,
                )
                for line in lines
            )
        return redirect(gateway.start_url(order))
    return render(
        request,
        "shop/checkout.html",
        {
            "form": form,
            "lines": lines,
            "subtotal": subtotal,
            "shop": shop,
            "needs_delivery": needs_delivery,
            "member": cart.member,
        },
    )


@require_http_methods(["GET", "POST"])
@never_cache
def gateway_view(request, token):
    if not settings.SHOP_DEMO_ORDERS:
        raise Http404
    site, shop = shop_settings(request)
    order = order_from_token(token, Order.objects.filter(site=site))
    if order is None:
        raise Http404
    if order.status != Order.Status.PENDING:
        return redirect("shop:order", token=token)
    if request.method == "POST":
        if request.POST.get("action") == "pay":
            if confirm_payment(order):
                Cart(request).clear()
                notify(request, order, shop)
                messages.success(request, "Pago completado. ¡Gracias por apoyar al club!")
            else:
                messages.error(
                    request,
                    "Una de las tallas se ha agotado mientras pagabas. No se ha cobrado nada.",
                )
            return redirect("shop:order", token=token)
        order.status = Order.Status.CANCELLED
        order.save(update_fields=["status", "updated_at"])
        messages.info(request, "Has cancelado el pago. Tu carrito sigue disponible.")
        return redirect("shop:cart")
    return render(
        request,
        "shop/gateway.html",
        {"order": order, "gateway": get_gateway(), "token": token},
    )


def confirm_payment(order):
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order.pk)
        if order.status != Order.Status.PENDING:
            return order.is_paid
        lines = list(order.lines.select_related("variant"))
        controlled = [line for line in lines if line.variant and line.variant.stock is not None]
        variants = {
            v.pk: v
            for v in ProductVariant.objects.select_for_update().filter(
                pk__in=[line.variant_id for line in controlled]
            )
        }
        needed = {}
        for line in controlled:
            needed[line.variant_id] = needed.get(line.variant_id, 0) + line.quantity
        if any(variants[pk].stock < amount for pk, amount in needed.items()):
            order.status = Order.Status.CANCELLED
            order.internal_notes = "Cancelado automáticamente: stock insuficiente al pagar."
            order.save(update_fields=["status", "internal_notes", "updated_at"])
            return False
        for pk, amount in needed.items():
            ProductVariant.objects.filter(pk=pk).update(stock=F("stock") - amount)
        order.status = Order.Status.PAID
        order.paid_at = timezone.now()
        order.payment_reference = get_gateway().new_payment_reference()
        order.save(update_fields=["status", "paid_at", "payment_reference", "updated_at"])
    return True


def notify(request, order, shop):
    order.refresh_from_db()
    club = ClubSettings.for_site(order.site)
    context = {
        "order": order,
        "lines": order.lines.all(),
        "shop": shop,
        "club": club,
        "status_url": request.build_absolute_uri(order_status_path(order)),
    }
    send_mail(
        f"Pedido {order.reference} confirmado · {club.club_name}",
        render_to_string("shop/email/order_confirmation.txt", context),
        None,
        [order.email],
        fail_silently=True,
    )
    staff = shop.orders_email or club.contact_email
    if staff:
        send_mail(
            f"Nuevo pedido {order.reference} ({order.total} €)",
            render_to_string("shop/email/order_staff.txt", context),
            None,
            [staff],
            fail_silently=True,
        )


def order_status_path(order):
    from django.urls import reverse

    return reverse("shop:order", args=[order_token(order)])


@never_cache
def order_view(request, token):
    if not settings.SHOP_DEMO_ORDERS:
        raise Http404
    site, shop = shop_settings(request)
    order = order_from_token(token, Order.objects.filter(site=site))
    if order is None:
        raise Http404
    response = render(
        request,
        "shop/order.html",
        {"order": order, "lines": order.lines.all(), "shop": shop},
    )
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Robots-Tag"] = "noindex"
    return response
