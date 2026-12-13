from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.utils import timezone

from .formatos import formatear_clp
from .forms import EdicionUsuarioAdminForm
from .models import Categoria, Juego, Pedido


admin.site.site_header = "Administración de Juego Manía"
admin.site.site_title = "Juego Manía"
admin.site.unregister(User)


@admin.register(User)
class UsuarioAdmin(UserAdmin):
    form = EdicionUsuarioAdminForm


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre')
    search_fields = ('nombre',)

@admin.register(Juego)
class JuegoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'categoria', 'get_precio_formateado', 'stock', 'disponible')
    list_filter = ('categoria', 'disponible')
    search_fields = ('nombre',)

    def get_precio_formateado(self, obj):
        return f"${obj.precio:,.0f}".replace(",", ".")
    get_precio_formateado.short_description = "Precio"

@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = (
        "codigo", "usuario", "cliente", "juego", "unidades", "total_clp", "fecha",
    )
    list_select_related = ("usuario", "juego")
    ordering = ("-fecha_pedido", "-pk")
    list_filter = ("juego", "fecha_pedido")
    search_fields = ("nombre_cliente", "correo", "codigo", "usuario__username", "juego__nombre")
    empty_value_display = "Sin registro"
    readonly_fields = (
        "codigo", "usuario", "juego", "precio_unitario", "cantidad", "total_clp",
        "nombre_cliente", "correo", "fecha_pedido",
    )
    fields = (
        "codigo", "fecha_pedido", "usuario", "nombre_cliente", "correo", "telefono",
        "juego", "cantidad", "precio_unitario", "total_clp",
    )

    class Media:
        css = {"all": ("Juegomania/pedidos_admin.css",)}

    @admin.display(description="Cliente", ordering="nombre_cliente")
    def cliente(self, pedido):
        return pedido.nombre_cliente

    @admin.display(description="Unid.", ordering="cantidad")
    def unidades(self, pedido):
        return pedido.cantidad

    @admin.display(description="Fecha", ordering="fecha_pedido")
    def fecha(self, pedido):
        return timezone.localtime(pedido.fecha_pedido).strftime("%d/%m/%Y %H:%M")

    @admin.display(description="Total")
    def total_clp(self, pedido):
        return formatear_clp(pedido.total)

    def has_add_permission(self, request):
        # Toda venta debe descontar stock mediante crear_pedido.
        return False

    def has_delete_permission(self, request, obj=None):
        # Borrar una venta elimina el comprobante y no revierte el descuento de stock.
        return False
