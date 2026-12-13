from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

from .forms import EdicionUsuarioAdminForm
from .models import Categoria, Juego, Pedido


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
    list_display = ('codigo', 'juego', 'nombre_cliente', 'cantidad', 'fecha_pedido')
    list_filter = ('juego',)
    search_fields = ('nombre_cliente', 'correo', 'codigo')
    readonly_fields = (
        "codigo", "usuario", "juego", "precio_unitario", "cantidad",
        "nombre_cliente", "correo", "fecha_pedido",
    )

    def has_add_permission(self, request):
        # Toda venta debe descontar stock mediante crear_pedido.
        return False
