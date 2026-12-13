from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F

from .models import Juego, Pedido


MAX_UNIDADES = 5


def validar_cantidad(cantidad):
    if type(cantidad) is not int or not 1 <= cantidad <= MAX_UNIDADES:
        raise ValidationError(f"La cantidad debe ser un entero entre 1 y {MAX_UNIDADES}.")


def validar_telefono(telefono):
    if not isinstance(telefono, str) or not telefono.strip() or "\x00" in telefono:
        raise ValidationError("Ingresa un teléfono de contacto.")
    return Pedido._meta.get_field("telefono").clean(telefono.strip(), None)


def identificador_valido(valor):
    """Limita los identificadores al rango positivo de BigAutoField."""
    return type(valor) is int and 1 <= valor <= 2**63 - 1


def _descontar_stock(juego_id, cantidad):
    # Comprobar y descontar en el mismo UPDATE evita usar un stock desactualizado.
    actualizados = Juego.objects.filter(
        pk=juego_id, disponible=True, stock__gte=cantidad
    ).update(stock=F("stock") - cantidad)
    if not actualizados:
        juego = Juego.objects.filter(pk=juego_id, disponible=True).only("stock").first()
        if juego is None:
            raise ValidationError("El juego no existe o no está disponible.")
        if not juego.stock:
            raise ValidationError("Este juego está agotado.")
        raise ValidationError("Stock insuficiente para la cantidad solicitada.")


def crear_pedido(*, usuario, juego_id, telefono, cantidad):
    """Registra una compra para la cuenta autenticada por el sitio o la API."""
    if (
        not isinstance(usuario, get_user_model()) or not usuario.is_authenticated
        or not usuario.is_active or usuario.pk is None or usuario._state.adding
    ):
        raise ValidationError("Inicia sesión para realizar un pedido.")
    if not identificador_valido(juego_id):
        raise ValidationError("Identificador de juego inválido.")
    validar_cantidad(cantidad)
    telefono = validar_telefono(telefono)

    with transaction.atomic():
        # En SQLite la primera consulta de esta transacción debe ser la escritura.
        _descontar_stock(juego_id, cantidad)
        cuenta = get_user_model().objects.filter(pk=usuario.pk, is_active=True).first()
        if cuenta is None:
            raise ValidationError("La cuenta ya no está activa.")
        juego = Juego.objects.only("precio", "nombre").get(pk=juego_id)
        return Pedido.objects.create(
            juego=juego,
            usuario=cuenta,
            precio_unitario=juego.precio,
            nombre_cliente=cuenta.first_name.strip() or cuenta.get_username(),
            correo=cuenta.email,
            telefono=telefono,
            cantidad=cantidad,
        )
