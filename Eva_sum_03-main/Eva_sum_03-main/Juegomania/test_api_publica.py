from django.test import SimpleTestCase
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import JSONRenderer
from rest_framework.settings import api_settings
from rest_framework.test import APITestCase

from .models import Categoria, Juego


class ConfiguracionAPITests(SimpleTestCase):
    def test_json_y_acceso_privado_por_defecto_sin_sesion_html(self):
        self.assertEqual(api_settings.DEFAULT_RENDERER_CLASSES, [JSONRenderer])
        self.assertEqual(api_settings.DEFAULT_PERMISSION_CLASSES, [IsAuthenticated])
        self.assertNotIn(SessionAuthentication, api_settings.DEFAULT_AUTHENTICATION_CLASSES)


class CategoriasAPITests(APITestCase):
    def test_categorias_en_json_sin_token_ni_paginacion(self):
        categorias = [Categoria.objects.create(nombre=f"Grupo {i}") for i in range(12)]
        respuesta = self.client.get("/api/categorias/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], "application/json")
        self.assertEqual(respuesta.json(), [{"id": c.pk, "nombre": c.nombre} for c in categorias])

    def test_no_permite_crear_categorias(self):
        respuesta = self.client.post("/api/categorias/", {"nombre": "Cartas"}, format="json")
        self.assertEqual(respuesta.status_code, 405)
        self.assertFalse(Categoria.objects.exists())

    def test_detalle_de_categoria_y_limite_del_identificador(self):
        categoria = Categoria.objects.create(nombre="Aventura")
        ruta = f"/api/categorias/{categoria.pk}/"
        self.assertEqual(self.client.get(ruta).json(), {"id": categoria.pk, "nombre": "Aventura"})
        self.assertEqual(self.client.get(f"/api/categorias/{2**80}/").status_code, 404)


class JuegosAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cartas = Categoria.objects.create(nombre="Cartas")
        cls.mesa = Categoria.objects.create(nombre="Mesa")
        datos = {"precio": 19990, "jugadores": "2 a 5", "edad_minima": 8, "imagen": "juegos/islas.jpg"}
        cls.islas = Juego.objects.create(nombre="Islas", categoria=cls.cartas, stock=3, **datos)
        cls.agotado = Juego.objects.create(nombre="Islas del sur", categoria=cls.mesa, stock=0, **datos)
        cls.otro = Juego.objects.create(nombre="Dominó", categoria=cls.mesa, stock=2, **datos)
        cls.oculto = Juego.objects.create(
            nombre="Islas ocultas", categoria=cls.cartas, disponible=False, stock=5, **datos
        )

    def test_listado_publico_en_una_consulta_con_imagen_absoluta_y_agotado(self):
        with self.assertNumQueries(1):
            respuesta = self.client.get("/api/juegos/", secure=True)
        self.assertEqual(respuesta.status_code, 200)
        juegos = respuesta.json()
        self.assertEqual([j["id"] for j in juegos], [self.islas.pk, self.agotado.pk, self.otro.pk])
        self.assertTrue(juegos[1]["agotado"])
        self.assertEqual(juegos[0], {
            "id": self.islas.pk, "nombre": "Islas", "categoria": "Cartas",
            "categoria_id": self.cartas.pk, "precio": 19990, "jugadores": "2 a 5",
            "edad_minima": 8, "stock": 3, "disponible": True, "agotado": False,
            "imagen": "https://testserver/media/juegos/islas.jpg",
        })

    def test_detalle_publico_y_juegos_inaccesibles(self):
        respuesta = self.client.get(f"/api/juegos/{self.islas.pk}/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json()["id"], self.islas.pk)
        for pk in (self.oculto.pk, 0, 9999, 2**80):
            self.assertEqual(self.client.get(f"/api/juegos/{pk}/").status_code, 404)

    def test_filtros_individuales_y_combinados_sin_incluir_ocultos(self):
        for parametros, esperados in (
            ({"buscar": " iSLaS "}, [self.islas, self.agotado]),
            ({"buscar": "DOMINÓ"}, [self.otro]),
            ({"buscar": ".*"}, []),
            ({"categoria": self.mesa.pk}, [self.agotado, self.otro]),
            ({"categoria": self.cartas.pk, "buscar": "islas"}, [self.islas]),
            ({"categoria": 99999}, []),
        ):
            with self.subTest(filtros=parametros):
                respuesta = self.client.get("/api/juegos/", parametros)
                self.assertEqual(respuesta.status_code, 200)
                self.assertEqual([j["id"] for j in respuesta.json()], [j.pk for j in esperados])

    def test_categoria_invalida_devuelve_error_de_campo(self):
        for valor in ("", "abc", "-1", "1.0", "0", "9" * 19, "9" * 5000):
            respuesta = self.client.get("/api/juegos/", {"categoria": valor})
            self.assertEqual(respuesta.status_code, 400)
            self.assertIn("categoria", respuesta.json())
