from unittest.mock import patch

from django.test import TestCase, override_settings

from .models import Categoria, Juego


@override_settings(DEBUG=False)
class PresentacionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.juego = Juego.objects.create(
            nombre="Dominó", categoria=Categoria.objects.create(nombre="Familiares"),
            jugadores="2 a 4", edad_minima=6, stock=1, precio=13990,
        )

    def test_busqueda_con_tildes_y_datos_del_juego(self):
        catalogo = self.client.get("/", {"q": "DOMINÓ"})
        self.assertContains(catalogo, "Dominó")
        self.assertContains(catalogo, 'for="busqueda"')
        self.assertContains(catalogo, 'for="categoria"')
        detalle = self.client.get(f"/juego/{self.juego.pk}/")
        for respuesta in (catalogo, detalle):
            self.assertContains(respuesta, "2 a 4 jugadores")
            self.assertContains(respuesta, "Desde 6 años")
        self.assertContains(detalle, "Stock disponible: 1 unidad")
        self.assertNotContains(detalle, "1 unidades")
        self.assertNotContains(self.client.get("/", {"q": ".*"}), "Dominó")

    def test_404_no_revela_datos_y_la_api_mantiene_json(self):
        Juego.objects.update(disponible=False)
        respuesta = self.client.get(f"/juego/{self.juego.pk}/")
        self.assertContains(respuesta, "Página no encontrada", status_code=404)
        self.assertNotContains(respuesta, self.juego.nombre, status_code=404)
        api = self.client.get("/api/ruta-inexistente/")
        self.assertEqual(api.status_code, 404)
        self.assertIn("detail", api.json())

    def test_500_sin_informacion_de_la_excepcion(self):
        self.client.raise_request_exception = False
        with patch.object(Categoria.objects, "all", side_effect=RuntimeError("dato interno")):
            respuesta = self.client.get("/")
        self.assertContains(respuesta, "Algo salió mal", status_code=500)
        self.assertNotContains(respuesta, "dato interno", status_code=500)
        with patch("Juegomania.api.views.ListaJuegos.get", side_effect=RuntimeError("dato interno")):
            api = self.client.get("/api/juegos/")
        self.assertEqual(api.status_code, 500)
        self.assertEqual(api.json(), {"detail": "Error interno del servidor."})
