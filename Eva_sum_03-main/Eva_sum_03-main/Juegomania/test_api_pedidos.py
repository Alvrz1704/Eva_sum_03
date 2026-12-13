from datetime import timedelta

from django.contrib.auth.models import User
from django.utils.dateparse import parse_datetime
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Categoria, Juego, Pedido
from .services import crear_pedido


class LecturaPedidosAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.luz = User.objects.create_user(username="luz", email="luz@example.org")
        cls.sol = User.objects.create_user(username="sol", email="sol@example.org")
        cls.personal = User.objects.create_user(username="personal", is_staff=True)
        cls.juego = Juego.objects.create(
            nombre="Islas", categoria=Categoria.objects.create(nombre="Cartas"),
            precio=24990, jugadores="2 a 4", edad_minima=8, stock=10,
        )
        cls.primero = crear_pedido(
            usuario=cls.luz, juego_id=cls.juego.pk, telefono="000000001", cantidad=2,
        )
        cls.ajeno = crear_pedido(
            usuario=cls.sol, juego_id=cls.juego.pk, telefono="000000002", cantidad=1,
        )
        cls.ultimo = crear_pedido(
            usuario=cls.luz, juego_id=cls.juego.pk, telefono="000000003", cantidad=1,
        )
        cls.detalle = f"/api/pedidos/{cls.primero.pk}/"

    def autenticar(self, usuario):
        token = RefreshToken.for_user(usuario).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_lectura_exige_jwt_incluso_con_sesion_del_sitio(self):
        for con_sesion in (False, True):
            if con_sesion:
                self.client.force_login(self.luz)
            for url in ("/api/pedidos/", self.detalle):
                with self.subTest(sesion=con_sesion, url=url):
                    self.assertEqual(self.client.get(url).status_code, 401)

    def test_listado_se_limita_al_titular_del_token_incluso_para_staff(self):
        for usuario, esperados, ajeno in (
            (self.luz, [self.ultimo.pk, self.primero.pk], self.ajeno),
            (self.sol, [self.ajeno.pk], self.primero),
            (self.personal, [], self.primero),
        ):
            with self.subTest(usuario=usuario.username):
                self.autenticar(usuario)
                respuesta = self.client.get("/api/pedidos/", {
                    "usuario": ajeno.usuario_id, "cliente": ajeno.usuario_id,
                    "propietario": ajeno.usuario_id, "id": ajeno.pk,
                })
                self.assertEqual(respuesta.status_code, 200)
                self.assertEqual([fila["id"] for fila in respuesta.json()], esperados)
                self.assertNotContains(respuesta, ajeno.codigo)
                self.assertNotContains(respuesta, ajeno.telefono)

    def test_listado_ordena_por_fecha_aunque_los_ids_no_coincidan_con_el_orden(self):
        self.autenticar(self.luz)
        Pedido.objects.filter(pk=self.primero.pk).update(
            fecha_pedido=self.ultimo.fecha_pedido + timedelta(days=1),
        )
        respuesta = self.client.get("/api/pedidos/")
        self.assertEqual(respuesta.status_code, 200)
        ids = [fila["id"] for fila in respuesta.json()]
        self.assertEqual(ids, [self.primero.pk, self.ultimo.pk])

    def test_detalle_propio_conserva_el_precio_incluso_si_el_juego_se_oculta(self):
        self.client.force_login(self.sol)
        self.autenticar(self.luz)
        Juego.objects.filter(pk=self.juego.pk).update(precio=31000, disponible=False)
        respuesta = self.client.get(self.detalle)
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self.assertEqual(parse_datetime(datos.pop("fecha_pedido")), self.primero.fecha_pedido)
        self.assertEqual(datos, {
            "id": self.primero.pk, "codigo": self.primero.codigo,
            "juego": self.juego.pk, "juego_nombre": self.juego.nombre,
            "cantidad": 2, "telefono": self.primero.telefono,
            "precio_unitario": 24990, "total": 49980,
        })

    def test_detalle_ajeno_o_inexistente_devuelve_404_incluso_para_staff(self):
        for usuario in (self.sol, self.personal):
            self.autenticar(usuario)
            for pk in (self.primero.pk, 0, 99999, 2**80):
                with self.subTest(usuario=usuario.username, pedido=pk):
                    respuesta = self.client.get(f"/api/pedidos/{pk}/", {"usuario": self.luz.pk})
                    self.assertNotContains(respuesta, self.primero.codigo, status_code=404)
                    self.assertNotContains(respuesta, self.primero.telefono, status_code=404)

    def test_pedido_antiguo_sin_cuenta_no_se_asigna_por_correo(self):
        Pedido.objects.filter(pk=self.primero.pk).update(usuario=None, precio_unitario=None)
        self.autenticar(self.luz)
        self.assertNotContains(self.client.get("/api/pedidos/"), self.primero.codigo)
        self.assertEqual(self.client.get(self.detalle).status_code, 404)
