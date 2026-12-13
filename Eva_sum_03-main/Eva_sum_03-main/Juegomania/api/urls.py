from django.urls import path
from django.views.decorators.cache import never_cache
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from . import views

app_name = "api"
urlpatterns = [
    path("token/", never_cache(TokenObtainPairView.as_view()), name="token"),
    path("token/refresh/", never_cache(TokenRefreshView.as_view()), name="renovar_token"),
    path("categorias/", views.ListaCategorias.as_view(), name="categorias"),
    path("categorias/<int:pk>/", views.DetalleCategoria.as_view(), name="categoria"),
    path("juegos/", never_cache(views.ListaJuegos.as_view()), name="juegos"),
    path("juegos/<int:pk>/", never_cache(views.DetalleJuego.as_view()), name="juego"),
    path("pedidos/", never_cache(views.ListaPedidos.as_view()), name="pedidos"),
    path("pedidos/<int:pk>/", never_cache(views.DetallePedido.as_view()), name="pedido"),
]
