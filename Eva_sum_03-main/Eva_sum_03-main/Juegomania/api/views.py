import re

from django.core.exceptions import ValidationError as ErrorDjango
from django.db import IntegrityError
from rest_framework import generics, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response

from ..models import Categoria, Juego
from ..services import crear_pedido, identificador_valido
from .serializers import (
    CambiosJuegoSerializer, CategoriaSerializer, FiltrosJuegoSerializer, JuegoSerializer,
    NuevoPedidoSerializer, PedidoSerializer,
)

LECTURA = ("get", "head", "options")


class DetallePorId(generics.RetrieveAPIView):
    http_method_names = LECTURA

    def get_object(self):
        if not identificador_valido(self.kwargs["pk"]):
            raise NotFound()
        return super().get_object()


class ListaCategorias(generics.ListAPIView):
    http_method_names = LECTURA
    permission_classes = [AllowAny]
    serializer_class = CategoriaSerializer
    queryset = Categoria.objects.order_by("pk")


class DetalleCategoria(DetallePorId):
    permission_classes = [AllowAny]
    serializer_class = CategoriaSerializer
    queryset = Categoria.objects.all()


class CatalogoAPI:
    permission_classes = [AllowAny]
    serializer_class = JuegoSerializer

    def get_queryset(self):
        juegos = Juego.objects.select_related("categoria").order_by("pk")
        if self.request.user.is_staff:
            return juegos
        return juegos.filter(disponible=True)


class ListaJuegos(CatalogoAPI, generics.ListAPIView):
    http_method_names = LECTURA

    def get_queryset(self):
        juegos = super().get_queryset()
        filtros = FiltrosJuegoSerializer(data=self.request.query_params.dict())
        filtros.is_valid(raise_exception=True)
        datos = filtros.validated_data
        if "categoria" in datos:
            juegos = juegos.filter(categoria_id=datos["categoria"])
        if datos.get("buscar"):
            # En SQLite, iregex permite comparar también vocales acentuadas en mayúsculas.
            juegos = juegos.filter(nombre__iregex=re.escape(datos["buscar"]))
        return juegos


class DetalleJuego(CatalogoAPI, DetallePorId):
    http_method_names = LECTURA + ("patch",)

    def get_permissions(self):
        if self.request.method == "PATCH":
            return [IsAdminUser()]
        return super().get_permissions()

    def patch(self, request, pk):
        juego = self.get_object()
        entrada = CambiosJuegoSerializer(data=request.data, partial=True)
        entrada.is_valid(raise_exception=True)
        # Actualizar solo las columnas recibidas evita sobrescribir el stock al cambiar el precio.
        if not Juego.objects.filter(pk=juego.pk).update(**entrada.validated_data):
            raise NotFound()
        return Response(self.get_serializer(self.get_object()).data)


class PedidosPropios:
    serializer_class = PedidoSerializer

    def get_queryset(self):
        return self.request.user.pedidos.select_related("juego").order_by("-fecha_pedido", "-pk")


class ListaPedidos(PedidosPropios, generics.ListAPIView):
    http_method_names = LECTURA + ("post",)

    def post(self, request):
        entrada = NuevoPedidoSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = entrada.validated_data
        try:
            pedido = crear_pedido(
                usuario=request.user, juego_id=datos["juego"],
                telefono=datos["telefono"], cantidad=datos["cantidad"],
            )
        except ErrorDjango as error:
            raise ValidationError({"detail": error.messages}) from error
        except IntegrityError:
            return Response(
                {"detail": "No se pudo guardar el pedido. Intenta de nuevo."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(self.get_serializer(pedido).data, status=status.HTTP_201_CREATED)


class DetallePedido(PedidosPropios, DetallePorId):
    pass
