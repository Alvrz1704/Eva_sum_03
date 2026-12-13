from django.contrib.auth.models import User
from django.test import Client
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Categoria, Juego, Pedido


class ActualizacionJuegosAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.personal = User.objects.create_user(username="personal", is_staff=True)
        cls.cliente = User.objects.create_user(username="luz", email="luz@example.org")
        cls.juego = Juego.objects.create(
            nombre="Islas", categoria=Categoria.objects.create(nombre="Cartas"),
            precio=24990, jugadores="2 a 4", edad_minima=8, stock=10,
        )
        cls.url = f"/api/juegos/{cls.juego.pk}/"

    def autenticar(self, usuario):
        token = RefreshToken.for_user(usuario).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def verificar_rechazo(self, datos, estado=400):
        antes = Juego.objects.values().get(pk=self.juego.pk)
        respuesta = self.client.patch(self.url, datos, format="json")
        self.assertEqual(respuesta.status_code, estado)
        self.assertTrue(respuesta.json())
        self.assertEqual(Juego.objects.values().get(pk=self.juego.pk), antes)

    def test_no_admite_sesion_administrativa_en_lugar_de_jwt(self):
        self.verificar_rechazo({"stock": 15}, 401)
        self.client.force_login(self.personal)
        self.verificar_rechazo({"stock": 15}, 401)

    def test_cliente_con_token_no_puede_modificar_ningun_juego(self):
        self.client.force_login(self.personal)
        self.autenticar(self.cliente)
        for disponible in (True, False):
            with self.subTest(disponible=disponible):
                Juego.objects.filter(pk=self.juego.pk).update(disponible=disponible)
                self.verificar_rechazo({"precio": 0, "stock": 50}, 403)
        self.verificar_rechazo({"is_staff": True}, 403)
        self.cliente.refresh_from_db()
        self.assertFalse(self.cliente.is_staff)

    def test_staff_sin_ser_superusuario_modifica_solo_el_campo_enviado(self):
        self.autenticar(self.personal)
        self.assertFalse(self.personal.is_superuser)
        for cambios in ({"stock": 15}, {"precio": 59990}, {"stock": 0, "precio": 0}):
            with self.subTest(cambios=cambios):
                antes = Juego.objects.values().get(pk=self.juego.pk)
                respuesta = self.client.patch(self.url, cambios, format="json")
                self.assertEqual(respuesta.status_code, 200)
                self.assertEqual(Juego.objects.values().get(pk=self.juego.pk), antes | cambios)

    def test_stock_y_precio_exigen_enteros_no_negativos(self):
        self.autenticar(self.personal)
        for campo in ("precio", "stock"):
            for valor in (-1, 1.5, 2.0, "2", False, None, 2**80):
                with self.subTest(campo=campo, valor=valor):
                    self.verificar_rechazo({campo: valor, "disponible": False})

    def test_disponible_exige_booleano_json(self):
        self.autenticar(self.personal)
        self.verificar_rechazo({})
        for valor in (0, 1, "false", "true", "", None):
            with self.subTest(disponible=valor):
                self.verificar_rechazo({"disponible": valor, "stock": 1})

    def test_campos_no_autorizados_impiden_toda_la_actualizacion(self):
        self.autenticar(self.personal)
        otra = Categoria.objects.create(nombre="Familiar")
        campos = {
            "id": 123, "nombre": "Otro", "categoria": otra.pk, "categoria_id": otra.pk,
            "imagen": "otra.jpg", "jugadores": "2", "edad_minima": 10,
            "is_staff": True, "desconocido": "valor",
        }
        for campo, valor in campos.items():
            with self.subTest(campo=campo):
                self.verificar_rechazo({campo: valor, "stock": 1})

    def test_juego_inexistente_devuelve_404_para_staff(self):
        self.autenticar(self.personal)
        for pk in (0, 99999, 2**80):
            with self.subTest(juego=pk):
                respuesta = self.client.patch(f"/api/juegos/{pk}/", {"stock": 5}, format="json")
                self.assertEqual(respuesta.status_code, 404)

    def test_staff_puede_ver_y_reactivar_un_juego_oculto_al_publico(self):
        visitante = Client()
        self.autenticar(self.personal)
        for disponible in (False, True):
            with self.subTest(disponible=disponible):
                respuesta = self.client.patch(self.url, {"disponible": disponible}, format="json")
                self.assertEqual(respuesta.status_code, 200)
                self.juego.refresh_from_db()
                self.assertIs(self.juego.disponible, disponible)
                self.assertEqual(self.client.get(self.url).status_code, 200)
                self.assertIn("no-store", self.client.get(self.url)["Cache-Control"])
                juegos_personal = self.client.get("/api/juegos/").json()
                self.assertEqual([j["id"] for j in juegos_personal], [self.juego.pk])
                estado = 200 if disponible else 404
                self.assertEqual(visitante.get(self.url).status_code, estado)
                self.assertEqual(visitante.get(f"/juego/{self.juego.pk}/").status_code, estado)
                esperados = [self.juego.pk] if disponible else []
                self.assertEqual([j["id"] for j in visitante.get("/api/juegos/").json()], esperados)
                catalogo = visitante.get("/").context["juegos"]
                self.assertEqual([j.pk for j in catalogo], esperados)

    def test_cliente_con_jwt_tampoco_ve_juegos_ocultos(self):
        Juego.objects.filter(pk=self.juego.pk).update(disponible=False)
        self.autenticar(self.cliente)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.get("/api/juegos/").json(), [])

    def test_reposicion_de_stock_habilita_la_compra_al_precio_actualizado(self):
        Juego.objects.filter(pk=self.juego.pk).update(stock=0)
        datos = {"juego": self.juego.pk, "cantidad": 1, "telefono": "000000001"}
        self.autenticar(self.cliente)
        self.assertEqual(self.client.post("/api/pedidos/", datos, format="json").status_code, 400)
        self.autenticar(self.personal)
        cambios = {"stock": 2, "precio": 34990}
        self.assertEqual(self.client.patch(self.url, cambios, format="json").status_code, 200)
        self.autenticar(self.cliente)
        respuesta = self.client.post("/api/pedidos/", datos, format="json")
        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(Pedido.objects.get().total, 34990)
        self.juego.refresh_from_db()
        self.assertEqual(self.juego.stock, 1)
