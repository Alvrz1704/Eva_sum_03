from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserChangeForm, UserCreationForm
from django.contrib.auth.models import User
from django.db.models.functions import Lower, Trim

from .models import Pedido
from .services import MAX_UNIDADES, validar_cantidad


def validar_correo(correo, usuario_id=None):
    correo = correo.strip().lower()
    if correo:
        cuentas = User.objects.exclude(pk=usuario_id).annotate(correo=Lower(Trim("email")))
        if cuentas.filter(correo=correo).exists():
            raise forms.ValidationError("Ya existe una cuenta con este correo electrónico.")
    return correo


class RegistroForm(UserCreationForm):
    first_name = forms.CharField(label="Nombre", max_length=150)
    email = forms.EmailField(label="Correo electrónico", max_length=254)

    class Meta(UserCreationForm.Meta):
        fields = ("username", "first_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs["class"] = "form-control"
        self.fields["username"].widget.attrs["autocomplete"] = "username"
        self.fields["first_name"].widget.attrs["autocomplete"] = "given-name"
        self.fields["email"].widget.attrs["autocomplete"] = "email"
        self.fields["password2"].label = "Confirmar contraseña"

    def clean_email(self):
        return validar_correo(self.cleaned_data["email"])


class EdicionUsuarioAdminForm(UserChangeForm):
    def clean_email(self):
        return validar_correo(self.cleaned_data["email"], self.instance.pk)


class InicioSesionForm(AuthenticationForm):
    error_messages = {
        "invalid_login": "El nombre de usuario o la contraseña son incorrectos.",
        "inactive": "El nombre de usuario o la contraseña son incorrectos.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"class": "form-control", "autocomplete": "username"}
        )
        self.fields["password"].widget.attrs["class"] = "form-control"


class CantidadField(forms.IntegerField):
    def to_python(self, value):
        # IntegerField acepta decimales como "2.0" si la fracción es cero.
        if isinstance(value, str) and value.strip() and not value.strip().isdecimal():
            raise forms.ValidationError(self.error_messages["invalid"], code="invalid")
        return super().to_python(value)


class PedidoForm(forms.Form):
    telefono = Pedido._meta.get_field("telefono").formfield(
        widget=forms.TextInput(attrs={"type": "tel", "autocomplete": "tel"})
    )
    cantidad = CantidadField(
        label=f"Cantidad (máximo {MAX_UNIDADES})",
        validators=[validar_cantidad],
        initial=1,
        error_messages={"invalid": f"Ingresa una cantidad entera entre 1 y {MAX_UNIDADES}."},
    )

    def __init__(self, *args, stock, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs["class"] = "form-control"
        self.fields["cantidad"].widget.attrs.update({"min": 1, "max": min(MAX_UNIDADES, stock)})
