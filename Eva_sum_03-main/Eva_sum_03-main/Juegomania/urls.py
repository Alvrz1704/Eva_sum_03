from django.contrib.auth.views import LogoutView
from django.urls import path
from . import views

urlpatterns = [
    path('', views.catalogo_view, name='catalogo'),
    path('registro/', views.registro_view, name='registro'),
    path('login/', views.InicioSesionView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('juego/<int:juego_id>/', views.detalle_juego_view, name='detalle_juego'),
    path('comprobante/', views.comprobante_view, name='comprobante'),
]
