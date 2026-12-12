from unittest.mock import patch

from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from .models import Categoria, Juego, Pedido


class CatalogoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.categoria = Categoria.objects.create(nombre="Estrategia")
        otra = Categoria.objects.create(nombre="Cartas")
        datos = dict(precio=15000, jugadores="2 a 4", edad_minima=8, stock=5)
        cls.juego = Juego.objects.create(nombre="Islas", categoria=cls.categoria, **datos)
        Juego.objects.create(nombre="Islas de cartas", categoria=otra, **datos)
        Juego.objects.create(nombre="Pueblos", categoria=cls.categoria, **datos)
        Juego.objects.create(nombre="Islas ocultas", categoria=cls.categoria, disponible=False, **datos)

    def test_busqueda_y_categoria_solo_muestran_juegos_disponibles(self):
        respuesta = self.client.get(
            reverse("catalogo"), {"q": "islas", "categoria": self.categoria.pk}
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertQuerySetEqual(respuesta.context["juegos"], [self.juego])

    def test_categoria_invalida_devuelve_catalogo_vacio(self):
        for valor in ("abc", "-1", "1.5", "9" * 100, "999"):
            with self.subTest(categoria=valor):
                respuesta = self.client.get(reverse("catalogo"), {"categoria": valor})
                self.assertContains(respuesta, "No hay juegos disponibles")
                self.assertQuerySetEqual(respuesta.context["juegos"], [])


class PedidoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.juego = Juego.objects.create(
            nombre="Rutas",
            categoria=Categoria.objects.create(nombre="Familiares"),
            jugadores="2 a 5",
            edad_minima=8,
            precio=15000,
            stock=5,
        )
        cls.url = reverse("detalle_juego", args=[cls.juego.pk])
        cls.datos = {
            "nombre": "Cliente de prueba",
            "correo": "cliente@example.org",
            "telefono": "000000000",
            "cantidad": "1",
        }

    def test_rechaza_cantidades_invalidas_sin_descontar(self):
        for cantidad in ("", "abc", "2.5", "-1", "0", "6", None):
            with self.subTest(cantidad=cantidad):
                datos = self.datos.copy()
                if cantidad is None:
                    datos.pop("cantidad")
                else:
                    datos["cantidad"] = cantidad
                respuesta = self.client.post(self.url, datos)
                self.assertEqual(respuesta.status_code, 200)
                self.assertIn("cantidad", respuesta.context["formulario"].errors)
        self.juego.refresh_from_db()
        self.assertEqual(self.juego.stock, 5)
        self.assertFalse(Pedido.objects.exists())

    def test_datos_de_contacto_invalidos_se_muestran_en_el_formulario(self):
        datos = self.datos | {"nombre": "  ", "correo": "incorrecto", "telefono": ""}
        respuesta = self.client.post(self.url, datos)
        self.assertEqual(set(respuesta.context["formulario"].errors), {"nombre", "correo", "telefono"})
        self.assertContains(respuesta, 'role="alert"', count=3)
        self.assertFalse(Pedido.objects.exists())

    def test_admite_el_limite_de_cinco(self):
        respuesta = self.client.post(self.url, self.datos | {"cantidad": "5"})
        self.assertRedirects(respuesta, reverse("comprobante"))
        self.assertEqual(Pedido.objects.get().cantidad, 5)
        self.juego.refresh_from_db()
        self.assertEqual(self.juego.stock, 0)

    def test_comprobante_muestra_codigo_del_pedido_y_total_en_clp(self):
        respuesta = self.client.post(self.url, self.datos | {"cantidad": "2"}, follow=True)
        pedido = Pedido.objects.get()
        self.assertContains(respuesta, f"#{pedido.codigo}</span>")
        self.assertContains(respuesta, "$30.000 CLP")

    def test_fallo_al_guardar_conserva_stock_y_comprobante_anterior(self):
        self.client.post(self.url, self.datos)
        primero = Pedido.objects.get()
        with patch.object(Pedido.objects, "create", side_effect=IntegrityError):
            respuesta = self.client.post(self.url, self.datos | {"cantidad": "2"})
        self.juego.refresh_from_db()
        self.assertEqual(self.juego.stock, 4)
        self.assertEqual(Pedido.objects.count(), 1)
        self.assertEqual(self.client.session["ultimo_pedido_id"], primero.pk)
        self.assertContains(respuesta, "No se pudo guardar el pedido", status_code=409)

    def test_no_se_vende_dos_veces_la_ultima_unidad(self):
        Juego.objects.filter(pk=self.juego.pk).update(stock=1)
        self.assertRedirects(self.client.post(self.url, self.datos), reverse("comprobante"))
        respuesta = self.client.post(self.url, self.datos)
        self.assertContains(respuesta, "agotado")
        self.assertEqual(Pedido.objects.count(), 1)
        self.juego.refresh_from_db()
        self.assertEqual(self.juego.stock, 0)

    def test_rechaza_stock_insuficiente_y_juego_oculto(self):
        Juego.objects.filter(pk=self.juego.pk).update(stock=1)
        respuesta = self.client.post(self.url, self.datos | {"cantidad": "2"})
        self.assertContains(respuesta, "Stock insuficiente")
        Juego.objects.filter(pk=self.juego.pk).update(disponible=False)
        self.assertEqual(self.client.post(self.url, self.datos).status_code, 404)
        self.juego.refresh_from_db()
        self.assertEqual(self.juego.stock, 1)
        self.assertFalse(Pedido.objects.exists())
