from django.contrib.auth.models import User
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Categoria, Juego, Pedido
from .services import crear_pedido


class MetodosAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(username="gerente", is_staff=True, is_superuser=True)
        cls.categoria = Categoria.objects.create(nombre="Familiar")
        cls.juego = Juego.objects.create(
            nombre="Islas", categoria=cls.categoria, precio=19990, stock=3,
            jugadores="2 a 4", edad_minima=8,
        )
        cls.pedido = crear_pedido(
            usuario=cls.admin, juego_id=cls.juego.pk, cantidad=1, telefono="000000000"
        )

    def test_escrituras_prohibidas_incluso_para_superusuario_titular(self):
        token = RefreshToken.for_user(self.admin).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        rutas = {
            "/api/categorias/": {"GET"},
            f"/api/categorias/{self.categoria.pk}/": {"GET"},
            "/api/juegos/": {"GET"},
            f"/api/juegos/{self.juego.pk}/": {"GET", "PATCH"},
            "/api/pedidos/": {"GET", "POST"},
            f"/api/pedidos/{self.pedido.pk}/": {"GET"},
        }
        for ruta, permitidos in rutas.items():
            self.assertEqual(self.client.get(ruta).status_code, 200)
            for metodo in {"POST", "PUT", "PATCH", "DELETE"} - permitidos:
                with self.subTest(ruta=ruta, metodo=metodo):
                    respuesta = self.client.generic(metodo, ruta)
                    self.assertEqual(respuesta.status_code, 405)
                    self.assertEqual(set(respuesta["Allow"].split(", ")), permitidos | {"HEAD", "OPTIONS"})
        self.assertEqual(Categoria.objects.count(), 1)
        self.assertEqual(Juego.objects.get().stock, 2)
        self.assertEqual(Pedido.objects.get().pk, self.pedido.pk)

    def test_privacidad_antes_de_informar_metodos_y_tokens_solo_por_post(self):
        self.assertEqual(self.client.delete(f"/api/pedidos/{self.pedido.pk}/").status_code, 401)
        for ruta in ("/api/token/", "/api/token/refresh/"):
            self.assertEqual(self.client.get(ruta).status_code, 405)
            self.assertEqual(self.client.delete(ruta).status_code, 405)
