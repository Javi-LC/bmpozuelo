import re
from decimal import Decimal

from django import forms

from club.models import ProductPage

from .models import POSTAL_CODE, Order

NAME_PATTERN = re.compile(r"^[A-ZÁÉÍÓÚÜÑ .'-]{1,12}$")


class AddToCartForm(forms.Form):
    quantity = forms.IntegerField(label="Cantidad", min_value=1, max_value=10, initial=1)

    def __init__(self, product, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.product = product
        variants = product.available_variants
        if product.variants.exists():
            self.fields["variant"] = forms.ChoiceField(
                label="Talla",
                choices=[(str(v.pk), v.label) for v in variants],
                widget=forms.RadioSelect,
                error_messages={"required": "Elige una talla."},
            )
        if product.kind == ProductPage.Kind.DONATION:
            self.fields["amount"] = forms.DecimalField(
                label="Importe (€)",
                min_value=product.minimum_amount,
                max_value=Decimal("5000"),
                decimal_places=2,
                initial=Decimal("20.00"),
            )
            self.fields["quantity"].widget = forms.HiddenInput()
            self.fields["quantity"].required = False
        if product.personalization_price is not None:
            self.fields["personalization_name"] = forms.CharField(
                label="Nombre a estampar (opcional)",
                max_length=12,
                required=False,
                help_text="Hasta 12 letras.",
            )
            self.fields["personalization_number"] = forms.IntegerField(
                label="Dorsal (opcional)", min_value=0, max_value=99, required=False
            )

    def clean_personalization_name(self):
        name = " ".join(self.cleaned_data.get("personalization_name", "").upper().split())
        if name and not NAME_PATTERN.match(name):
            raise forms.ValidationError("Usa solo letras, espacios, puntos o guiones.")
        return name

    def selected_variant(self):
        variant_id = self.cleaned_data.get("variant")
        if not variant_id:
            return None
        return self.product.variants.filter(pk=variant_id).first()


class CheckoutForm(forms.ModelForm):
    privacy = forms.BooleanField(
        label="He leído la información de privacidad y acepto que el club use estos datos "
        "solo para gestionar mi pedido.",
        error_messages={"required": "Debes aceptar la información de privacidad."},
    )

    class Meta:
        model = Order
        fields = [
            "full_name",
            "email",
            "phone",
            "delivery",
            "address",
            "city",
            "postal_code",
            "province",
            "member_number",
            "customer_notes",
        ]
        widgets = {
            "delivery": forms.RadioSelect,
            "customer_notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, needs_delivery=True, member=False, shop=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.needs_delivery = needs_delivery
        self.member = member
        self.shop = shop
        self.fields["phone"].widget.attrs.update(autocomplete="tel", inputmode="tel")
        self.fields["email"].widget.attrs.update(autocomplete="email")
        self.fields["full_name"].widget.attrs.update(autocomplete="name")
        self.fields["postal_code"].widget.attrs.update(
            autocomplete="postal-code", inputmode="numeric", maxlength="5"
        )
        self.fields["address"].widget.attrs.update(autocomplete="street-address")
        if needs_delivery:
            self.fields["delivery"].choices = [
                (Order.Delivery.PICKUP, "Recogida en el club (gratis)"),
                (
                    Order.Delivery.SHIPPING,
                    "Envío a domicilio (fuera de la provincia de Ciudad Real)",
                ),
            ]
            self.fields["delivery"].initial = Order.Delivery.PICKUP
        else:
            del self.fields["delivery"]
            for name in ("address", "city", "postal_code", "province"):
                del self.fields[name]
        if member:
            self.fields["member_number"].required = True
            self.fields[
                "member_number"
            ].help_text = "El club lo comprobará antes de preparar el pedido."
        else:
            del self.fields["member_number"]

    def clean(self):
        data = super().clean()
        if not self.needs_delivery:
            data["delivery"] = Order.Delivery.EMAIL
            return data
        if data.get("delivery") == Order.Delivery.SHIPPING:
            for name in ("address", "city", "postal_code", "province"):
                if not data.get(name):
                    self.add_error(name, "Necesitamos este dato para el envío.")
            postal_code = data.get("postal_code", "")
            if postal_code and self.shop and not self.shop.allows_shipping_to(postal_code):
                self.add_error(
                    "postal_code",
                    "No hacemos envíos dentro de la provincia de Ciudad Real. "
                    "Elige la recogida en el club.",
                )
        return data

    def clean_postal_code(self):
        value = self.cleaned_data.get("postal_code", "").strip()
        if value:
            POSTAL_CODE(value)
        return value
