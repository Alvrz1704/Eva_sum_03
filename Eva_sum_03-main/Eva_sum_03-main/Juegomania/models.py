import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Categoria(models.Model):
    nombre = models.CharField(max_length=100, unique=True, verbose_name="Nombre de Categoría")

    def __str__(self):
        return self.nombre

class Juego(models.Model):
    nombre = models.CharField(max_length=150, verbose_name="Nombre del Juego")
    categoria = models.ForeignKey(Categoria, on_delete=models.CASCADE, verbose_name="Categoría")
    imagen = models.ImageField(upload_to='juegos/', verbose_name="Imagen de la Caja")
    precio = models.PositiveIntegerField(verbose_name="Precio (CLP)")
    jugadores = models.CharField(max_length=50, verbose_name="Cantidad de Jugadores")
    edad_minima = models.PositiveIntegerField(verbose_name="Edad Mínima")
    stock = models.PositiveIntegerField(verbose_name="Stock en Bodega")
    disponible = models.BooleanField(default=True, verbose_name="Disponible para la venta")

    def __str__(self):
        return self.nombre

class Pedido(models.Model):
    codigo = models.CharField(max_length=36, unique=True, editable=False, verbose_name="Código de Pedido")
    juego = models.ForeignKey(Juego, on_delete=models.PROTECT, verbose_name="Juego")
    # Los pedidos anteriores a la migración 0003 carecen de cuenta y precio histórico.
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="pedidos",
        null=True, editable=False, verbose_name="Cuenta",
    )
    precio_unitario = models.PositiveIntegerField(
        null=True, editable=False, verbose_name="Precio unitario (CLP)"
    )
    nombre_cliente = models.CharField(max_length=150, verbose_name="Nombre de quien pide")
    correo = models.EmailField(verbose_name="Correo Electrónico")
    telefono = models.CharField(max_length=20, verbose_name="Teléfono")
    cantidad = models.PositiveIntegerField(verbose_name="Cantidad de Unidades")
    fecha_pedido = models.DateTimeField(auto_now_add=True, verbose_name="Fecha y Hora")

    @property
    def total(self):
        if self.precio_unitario is None:
            return None
        return self.precio_unitario * self.cantidad

    def save(self, *args, **kwargs):
        if self._state.adding and (self.usuario_id is None or self.precio_unitario is None):
            raise ValidationError("Cada pedido nuevo requiere una cuenta y el precio de compra.")
        if not self.codigo:
            self.codigo = uuid.uuid4().hex.upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Pedido {self.codigo} - {self.nombre_cliente}"
