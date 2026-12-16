from datetime import timedelta

from django import forms
from django.core import signing
from django.core.validators import RegexValidator
from django.utils import timezone

from .models import MembershipRequest, SponsorshipRequest

PHONE = RegexValidator(r"^\+?[\d\s().-]{9,20}$", "Escribe un teléfono válido, con 9 cifras o más.")
MIN_SECONDS = 2
MAX_PER_EMAIL = 3
SALT = "support.form"


class SupportForm(forms.ModelForm):
    privacy = forms.BooleanField(
        label="He leído la información sobre protección de datos.",
        error_messages={"required": "Confirma que has leído la información."},
    )
    # Campo trampa: no se muestra a las personas y los robots suelen rellenarlo.
    website = forms.CharField(
        label="No rellenes este campo",
        required=False,
        widget=forms.TextInput(attrs={"tabindex": "-1", "autocomplete": "off"}),
    )
    started = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, site=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.site = site
        self.fields["started"].initial = signing.dumps(timezone.now().timestamp(), salt=SALT)
        self.fields["full_name"].widget.attrs["autocomplete"] = "name"
        self.fields["email"].widget.attrs["autocomplete"] = "email"
        self.fields["phone"].widget.input_type = "tel"
        self.fields["phone"].widget.attrs["autocomplete"] = "tel"
        self.fields["phone"].validators.append(PHONE)
        self.fields["message"].widget.attrs["rows"] = 4

    def clean_started(self):
        value = self.cleaned_data["started"]
        try:
            started = signing.loads(value, salt=SALT, max_age=24 * 60 * 60)
        except signing.BadSignature:
            started = None
        if started is None or timezone.now().timestamp() - started < MIN_SECONDS:
            # La página se vuelve a mostrar con una marca nueva y los datos escritos.
            self.data = self.data.copy()
            self.data[self.add_prefix("started")] = self.fields["started"].initial
            raise forms.ValidationError("No hemos podido validar el envío. Inténtalo de nuevo.")
        return value

    def clean(self):
        data = super().clean()
        email = data.get("email")
        if email and self.site:
            recent = self._meta.model.objects.filter(
                site=self.site,
                email__iexact=email,
                created_at__gte=timezone.now() - timedelta(days=1),
            )
            if recent.count() >= MAX_PER_EMAIL:
                raise forms.ValidationError(
                    "Ya hemos recibido varias solicitudes con este correo. "
                    "Te responderemos lo antes posible."
                )
        return data

    @property
    def is_spam(self):
        return bool(self.cleaned_data.get("website"))


class MembershipForm(SupportForm):
    adult = forms.BooleanField(
        label="Soy mayor de edad. Si el carné es para un menor, hago yo la solicitud "
        "y no incluyo aquí sus datos.",
        error_messages={"required": "La solicitud debe hacerla una persona mayor de edad."},
    )

    class Meta:
        model = MembershipRequest
        fields = ["kind", "full_name", "email", "phone", "message"]
        widgets = {"kind": forms.RadioSelect}


class SponsorshipForm(SupportForm):
    class Meta:
        model = SponsorshipRequest
        fields = ["company", "full_name", "email", "phone", "interest", "message"]
        labels = {"full_name": "Persona de contacto"}
        widgets = {"interest": forms.RadioSelect}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["company"].widget.attrs["autocomplete"] = "organization"
