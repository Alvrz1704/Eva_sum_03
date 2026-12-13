from unittest.mock import patch

from django.contrib.auth.models import User
from django.db import IntegrityError
from django.test import Client
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Categoria, Juego, Pedido


class CrearPedidoAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.luz = User.objects.create_user(
            username="luz", first_name="Luz", email="luz@example.org",
        )
        cls.sol = User.objects.create_user(username="sol", email="sol@example.org")
        cls.juego = Juego.objects.create(
            nombre="Islas", categoria=Categoria.objects.create(nombre="Cartas"),
            precio=24990, jugadores="2 a 4", edad_minima=8, stock=10,
        )
        cls.datos = {"juego": cls.juego.pk, "cantidad": 2, "telefono": "000000001"}

    def setUp(self):
        token = RefreshToken.for_user(self.luz).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def verificar_rechazo(self, datos, estado=400):
        stock = Juego.objects.get(pk=self.juego.pk).stock
        respuesta = self.client.post("/api/pedidos/", datos, format="json")
        self.assertEqual(respuesta.status_code, estado)
        self.assertTrue(respuesta.json())
        self.assertFalse(Pedido.objects.exists())
        self.juego.refresh_from_db()
        self.assertEqual(self.juego.stock, stock)

    def test_sin_jwt_no_permite_comprar_ni_con_sesion_web(self):
        self.client.credentials()
        self.verificar_rechazo(self.datos, 401)
        self.client.force_login(self.luz)
        self.verificar_rechazo(self.datos, 401)

    def test_fallo_de_insercion_revierte_el_descuento(self):
        with patch.object(Pedido.objects, "create", side_effect=IntegrityError):
            self.verificar_rechazo(self.datos, 409)

    def test_cuerpo_debe_ser_objeto_y_contener_los_tres_campos(self):
        for datos in ([], {}, {"juego": self.juego.pk}, [self.datos]):
            self.verificar_rechazo(datos)

    def test_titular_y_datos_de_contacto_provienen_del_token_y_su_cuenta(self):
        self.client.force_login(self.sol)
        respuesta = self.client.post("/api/pedidos/", self.datos, format="json")
        self.assertEqual(respuesta.status_code, 201)
        pedido = Pedido.objects.get()
        self.assertEqual(pedido.usuario, self.luz)
        self.assertEqual(pedido.nombre_cliente, self.luz.first_name)
        self.assertEqual(pedido.correo, self.luz.email)
        self.assertEqual(pedido.telefono, self.datos["telefono"])
        self.assertEqual(pedido.juego, self.juego)
        self.assertEqual(pedido.cantidad, 2)
        self.assertEqual(pedido.precio_unitario, 24990)
        self.assertEqual(pedido.total, 49980)
        self.assertTrue(pedido.codigo)
        self.juego.refresh_from_db()
        self.assertEqual(self.juego.stock, 8)
        self.assertEqual(respuesta.json()["codigo"], pedido.codigo)
        self.assertEqual(respuesta.json()["total"], pedido.total)
        detalle = self.client.get(f"/api/pedidos/{pedido.pk}/")
        self.assertEqual(respuesta.json(), detalle.json())

    def test_no_admite_campos_ajenos_ni_datos_controlados_por_el_servidor(self):
        campos = {
            "usuario": self.sol.pk, "usuario_id": self.sol.pk, "propietario": self.sol.pk,
            "nombre_cliente": "Sol", "correo": self.sol.email, "precio_unitario": 1,
            "total": 1, "codigo": "OTRO", "fecha_pedido": "2026-01-01T00:00:00Z",
            "is_staff": True, "desconocido": "valor",
        }
        for campo, valor in campos.items():
            with self.subTest(campo=campo):
                self.verificar_rechazo(self.datos | {campo: valor})
        self.luz.refresh_from_db()
        self.assertFalse(self.luz.is_staff)

    def test_requiere_los_tres_campos_y_un_objeto_json(self):
        for campo in self.datos:
            with self.subTest(falta=campo):
                datos = self.datos.copy()
                del datos[campo]
                self.verificar_rechazo(datos)
        self.verificar_rechazo([self.datos])

    def test_rechaza_cantidades_fuera_de_rango_y_tipos_json_incorrectos(self):
        for cantidad in (0, -1, 6, 1.5, 2.0, True, "2", None):
            with self.subTest(cantidad=cantidad):
                self.verificar_rechazo(self.datos | {"cantidad": cantidad})

    def test_rechaza_juego_inexistente_o_identificador_invalido(self):
        for juego in (99999, 2**80, -1, 0, str(self.juego.pk), float(self.juego.pk), True, None):
            with self.subTest(juego=juego):
                self.verificar_rechazo(self.datos | {"juego": juego})

    def test_rechaza_telefono_invalido(self):
        for telefono in ("", "   ", "9" * 21, 123, None, True, "123\x00"):
            with self.subTest(telefono=telefono):
                self.verificar_rechazo(self.datos | {"telefono": telefono})

    def test_rechaza_juego_oculto_agotado_o_con_stock_insuficiente(self):
        for disponible, stock in ((False, 10), (True, 0), (True, 1)):
            with self.subTest(disponible=disponible, stock=stock):
                Juego.objects.filter(pk=self.juego.pk).update(disponible=disponible, stock=stock)
                self.verificar_rechazo(self.datos)

    def test_api_y_sitio_comparten_limites_precio_y_stock(self):
        sitio = Client()
        sitio.force_login(self.luz)
        url = f"/juego/{self.juego.pk}/"
        for cantidad in (1, 5):
            with self.subTest(cantidad=cantidad):
                Juego.objects.filter(pk=self.juego.pk).update(stock=2 * cantidad)
                datos = {"cantidad": cantidad, "telefono": self.datos["telefono"]}
                web = sitio.post(url, datos)
                self.assertEqual(web.status_code, 302)
                pedido_web = Pedido.objects.get(pk=sitio.session["ultimo_pedido_id"])
                api = self.client.post("/api/pedidos/", self.datos | datos, format="json")
                self.assertEqual(api.status_code, 201)
                self.assertNotEqual(api.json()["codigo"], pedido_web.codigo)
                self.assertEqual(api.json()["total"], pedido_web.total)
                self.juego.refresh_from_db()
                self.assertEqual(self.juego.stock, 0)
