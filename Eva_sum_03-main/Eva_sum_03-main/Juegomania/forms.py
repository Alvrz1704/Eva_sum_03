from django import forms


class PedidoForm(forms.Form):
    nombre = forms.CharField(label="Nombre del cliente", max_length=150)
    correo = forms.EmailField(label="Correo electrónico")
    telefono = forms.CharField(label="Teléfono", max_length=20)
    cantidad = forms.IntegerField(
        label="Cantidad (máximo 5)",
        min_value=1,
        max_value=5,
        initial=1,
        error_messages={"invalid": "Ingresa una cantidad entera entre 1 y 5."},
    )

    def __init__(self, *args, stock, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs["class"] = "form-control"
        self.fields["telefono"].widget.attrs["type"] = "tel"
        self.fields["cantidad"].widget.attrs["max"] = min(5, stock)
