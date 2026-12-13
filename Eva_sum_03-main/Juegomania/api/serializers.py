from rest_framework import serializers

from ..models import Categoria, Juego, Pedido
from ..services import identificador_valido, validar_cantidad, validar_telefono


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ("id", "nombre")
        read_only_fields = fields


class JuegoSerializer(serializers.ModelSerializer):
    categoria = serializers.CharField(source="categoria.nombre", read_only=True)
    agotado = serializers.SerializerMethodField()
    imagen = serializers.ImageField(read_only=True, use_url=True)

    class Meta:
        model = Juego
        fields = (
            "id", "nombre", "categoria", "categoria_id", "precio", "jugadores",
            "edad_minima", "stock", "disponible", "agotado", "imagen",
        )
        read_only_fields = fields

    def get_agotado(self, juego):
        return juego.stock == 0


class FiltrosJuegoSerializer(serializers.Serializer):
    categoria = serializers.CharField(required=False, max_length=19)
    buscar = serializers.CharField(required=False, allow_blank=True, max_length=150)

    def validate_categoria(self, valor):
        if not valor.isdecimal() or not identificador_valido(int(valor)):
            raise serializers.ValidationError("Ingresa un identificador de categoría entero y positivo.")
        return int(valor)


class PedidoSerializer(serializers.ModelSerializer):
    juego_nombre = serializers.CharField(source="juego.nombre", read_only=True)
    total = serializers.IntegerField(read_only=True)

    class Meta:
        model = Pedido
        fields = (
            "id", "codigo", "juego", "juego_nombre", "cantidad", "precio_unitario",
            "total", "telefono", "fecha_pedido",
        )
        read_only_fields = fields


class EntradaJSON(serializers.Serializer):
    """Impide omitir campos desconocidos o convertir tipos JSON de forma implícita."""

    def to_internal_value(self, data):
        if not isinstance(data, dict) or not data:
            raise serializers.ValidationError({"detail": "Envía un objeto JSON con datos."})
        errores = {}
        for nombre, valor in data.items():
            campo = self.fields.get(nombre)
            if campo is None:
                errores[nombre] = ["Campo no permitido."]
            elif isinstance(campo, serializers.IntegerField) and type(valor) is not int:
                errores[nombre] = ["Ingresa un número entero."]
            elif isinstance(campo, serializers.CharField) and not isinstance(valor, str):
                errores[nombre] = ["Ingresa un texto."]
            elif isinstance(campo, serializers.BooleanField) and type(valor) is not bool:
                errores[nombre] = ["Usa true o false como valor booleano."]
        if errores:
            raise serializers.ValidationError(errores)
        return super().to_internal_value(data)


class NuevoPedidoSerializer(EntradaJSON):
    juego = serializers.IntegerField(min_value=1, max_value=2**63 - 1)
    telefono = serializers.CharField(validators=[validar_telefono])
    cantidad = serializers.IntegerField(validators=[validar_cantidad])


class CambiosJuegoSerializer(EntradaJSON):
    precio = serializers.IntegerField(validators=Juego._meta.get_field("precio").validators)
    stock = serializers.IntegerField(validators=Juego._meta.get_field("stock").validators)
    disponible = serializers.BooleanField()
