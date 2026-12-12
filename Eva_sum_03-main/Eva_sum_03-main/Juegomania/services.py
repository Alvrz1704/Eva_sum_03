from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F

from .models import Juego, Pedido


@transaction.atomic
def crear_pedido(*, juego_id, nombre, correo, telefono, cantidad):
    """Descuenta y registra el pedido en la misma transacción."""
    if type(cantidad) is not int or not 1 <= cantidad <= 5:
        raise ValidationError("La cantidad debe ser un entero entre 1 y 5.")

    # Comprobar y descontar en el mismo UPDATE evita usar un stock desactualizado.
    actualizados = Juego.objects.filter(
        pk=juego_id, disponible=True, stock__gte=cantidad
    ).update(stock=F("stock") - cantidad)
    if not actualizados:
        raise ValidationError("Stock insuficiente o juego no disponible.")

    return Pedido.objects.create(
        juego_id=juego_id,
        nombre_cliente=nombre,
        correo=correo,
        telefono=telefono,
        cantidad=cantidad,
    )
