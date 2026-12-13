import secrets
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models.deletion import ProtectedError
from django.test import Client, TestCase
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
        cls.usuario = User.objects.create_user(
            username="luz", first_name="Luz", email="cliente@example.org"
        )
        cls.datos = {"telefono": "000000000", "cantidad": "1"}

    def setUp(self):
        self.client.force_login(self.usuario)

    def test_detalle_publico_invita_a_ingresar_solo_si_hay_stock(self):
        visitante = Client()
        respuesta = visitante.get(self.url)
        self.assertContains(respuesta, self.juego.nombre)
        self.assertContains(respuesta, "Inicia sesión para pedir")
        self.assertNotContains(respuesta, 'name="telefono"')
        Juego.objects.update(stock=0)
        agotado = visitante.get(self.url)
        self.assertContains(agotado, "Producto Agotado")
        self.assertNotContains(agotado, "Inicia sesión para pedir")

    def test_post_anonimo_requiere_ingreso_y_regresa_al_juego_sin_comprar(self):
        clave = secrets.token_urlsafe()
        self.usuario.set_password(clave)
        self.usuario.save()
        visitante = Client()
        detalle = self.url + "?origen=catalogo"
        respuesta = visitante.post(detalle, self.datos, follow=True)
        self.assertTemplateUsed(respuesta, "Juegomania/login.html")
        self.assertEqual(respuesta.context["next"], detalle)
        regreso = visitante.post(reverse("login"), {
            "username": self.usuario.username, "password": clave, "next": detalle,
        })
        self.assertRedirects(regreso, detalle)
        self.assertFalse(Pedido.objects.exists())
        self.juego.refresh_from_db()
        self.assertEqual(self.juego.stock, 5)
        self.assertRedirects(visitante.post(detalle, self.datos), reverse("comprobante"))
        self.assertEqual(Pedido.objects.get().usuario, self.usuario)

    def test_sin_token_csrf_no_se_crea_un_pedido(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.usuario)
        self.assertEqual(cliente.post(self.url, self.datos).status_code, 403)
        self.assertFalse(Pedido.objects.exists())

    def test_comprobante_solo_para_el_titular_aunque_se_cambie_el_id_de_sesion(self):
        self.client.post(self.url, self.datos)
        url = reverse("comprobante")
        otro = Client()
        self.assertRedirects(otro.get(url), f"{reverse('login')}?next={url}")
        otro.force_login(User.objects.create_user(username="otro"))
        self.assertRedirects(otro.get(url), reverse("catalogo"))
        sesion = otro.session
        sesion["ultimo_pedido_id"] = Pedido.objects.get().pk
        sesion.save()
        self.assertEqual(otro.get(url).status_code, 404)

    def test_solo_pide_telefono_y_cantidad_e_ignora_campos_ajenos(self):
        detalle = self.client.get(self.url)
        self.assertEqual(list(detalle.context["formulario"].fields), ["telefono", "cantidad"])
        otro = User.objects.create_user(username="otra_cuenta")
        datos = self.datos | {
            "usuario": otro.pk, "usuario_id": otro.pk, "juego_id": 999,
            "nombre": "Otro", "nombre_cliente": "Otro", "correo": "otro@example.org",
            "precio_unitario": 1, "total": 1, "codigo": "INVENTADO",
        }
        self.assertRedirects(self.client.post(self.url, datos), reverse("comprobante"))
        pedido = Pedido.objects.get()
        self.assertEqual(pedido.usuario, self.usuario)
        self.assertEqual(pedido.nombre_cliente, self.usuario.first_name)
        self.assertEqual(pedido.correo, self.usuario.email)
        self.assertEqual(pedido.juego, self.juego)
        self.assertEqual(pedido.precio_unitario, 15000)
        self.assertNotEqual(pedido.codigo, datos["codigo"])

    def test_el_comprobante_conserva_precio_y_contacto_originales(self):
        self.client.post(self.url, self.datos | {"cantidad": "2"})
        Juego.objects.update(precio=20000)
        User.objects.update(first_name="Nuevo", email="nuevo@example.org")
        respuesta = self.client.get(reverse("comprobante"))
        self.assertContains(respuesta, "$30.000 CLP")
        self.assertContains(respuesta, self.usuario.first_name)
        self.assertContains(respuesta, self.usuario.email)
        self.assertNotContains(respuesta, "$40.000 CLP")

    def test_protege_la_cuenta_y_el_juego_de_un_pedido(self):
        self.client.post(self.url, self.datos)
        for registro in (self.usuario, self.juego):
            with self.assertRaises(ProtectedError):
                registro.delete()
        self.assertEqual(Pedido.objects.count(), 1)

    def test_los_pedidos_nuevos_requieren_cuenta_y_precio(self):
        for cuenta, precio in ((None, 100), (self.usuario, None)):
            with self.assertRaises(ValidationError):
                Pedido.objects.create(
                    juego=self.juego, usuario=cuenta, precio_unitario=precio,
                    cantidad=1, telefono="000000000",
                )

    def test_rechaza_cantidades_invalidas_sin_descontar(self):
        for cantidad in ("", "abc", "2.5", "2.0", "0_1", "-1", "0", "6", None):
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

    def test_telefono_invalido_se_muestra_en_el_formulario(self):
        for telefono in ("", "   ", "9" * 21):
            respuesta = self.client.post(self.url, self.datos | {"telefono": telefono})
            self.assertEqual(set(respuesta.context["formulario"].errors), {"telefono"})
            self.assertContains(respuesta, 'role="alert"', count=1)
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
        self.assertEqual(self.client.get(reverse("detalle_juego", args=[2**80])).status_code, 404)
        Juego.objects.filter(pk=self.juego.pk).update(stock=1)
        respuesta = self.client.post(self.url, self.datos | {"cantidad": "2"})
        self.assertContains(respuesta, "Stock insuficiente")
        Juego.objects.filter(pk=self.juego.pk).update(disponible=False)
        self.assertEqual(self.client.post(self.url, self.datos).status_code, 404)
        self.juego.refresh_from_db()
        self.assertEqual(self.juego.stock, 1)
        self.assertFalse(Pedido.objects.exists())
