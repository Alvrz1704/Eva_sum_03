from django.contrib.auth.views import LogoutView
from django.templatetags.static import static
from django.urls import path
from django.views.generic import RedirectView
from . import views

urlpatterns = [
    path('favicon.ico', RedirectView.as_view(url=static('Juegomania/dado.svg'))),
    path('', views.catalogo_view, name='catalogo'),
    path('registro/', views.registro_view, name='registro'),
    path('login/', views.InicioSesionView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('juego/<int:juego_id>/', views.detalle_juego_view, name='detalle_juego'),
    path('mis-pedidos/', views.mis_pedidos_view, name='mis_pedidos'),
    path('comprobante/', views.comprobante_view, name='comprobante'),
    path('comprobante/<int:pedido_id>/', views.comprobante_view, name='comprobante_pedido'),
]
