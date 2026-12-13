from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Categoria, Juego, Pedido
from .services import crear_pedido


class PedidosDeCuentaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.luz = User.objects.create_user(username="luz", first_name="Luz", email="luz@example.org")
        cls.sol = User.objects.create_user(username="sol", first_name="Sol", email="sol@example.org")
        cls.personal = User.objects.create_user(username="personal", is_staff=True)
        cls.juego = Juego.objects.create(
            nombre="Islas", categoria=Categoria.objects.create(nombre="Cartas"),
            precio=19990, jugadores="2 a 4", edad_minima=8, stock=10,
        )
        cls.primero = crear_pedido(usuario=cls.luz, juego_id=cls.juego.pk, telefono="000000001", cantidad=2)
        cls.ajeno = crear_pedido(usuario=cls.sol, juego_id=cls.juego.pk, telefono="000000002", cantidad=1)
        cls.ultimo = crear_pedido(usuario=cls.luz, juego_id=cls.juego.pk, telefono="000000003", cantidad=1)
        cls.url = reverse("comprobante_pedido", args=[cls.primero.pk])

    def test_visitante_debe_iniciar_sesion_para_ver_el_comprobante(self):
        respuesta = self.client.get(self.url)
        self.assertRedirects(respuesta, f"{reverse('login')}?next={self.url}")

    def test_comprobante_propio_sin_depender_del_ultimo_pedido(self):
        self.client.force_login(self.luz)
        sesion = self.client.session
        sesion["ultimo_pedido_id"] = self.ultimo.pk
        sesion.save()
        Juego.objects.update(precio=30000, disponible=False)
        respuesta = self.client.get(self.url)
        fecha = timezone.localtime(self.primero.fecha_pedido).strftime("%d/%m/%Y %H:%M")
        for dato in (self.primero.codigo, "Islas", "Luz", self.luz.email, "000000001",
                     "2 unidades", "$39.980 CLP", fecha):
            self.assertContains(respuesta, dato)
        self.assertNotContains(respuesta, self.ultimo.codigo)
        self.assertIn("no-store", respuesta["Cache-Control"])
        self.assertContains(self.client.get(reverse("comprobante")), self.ultimo.codigo)

    def test_comprobante_ajeno_responde_404_incluso_al_personal(self):
        for visitante in (self.sol, self.personal):
            self.client.force_login(visitante)
            for pk in (self.primero.pk, 0, 99999, 2**80):
                with self.subTest(visitante=visitante.username, pedido=pk):
                    url = reverse("comprobante_pedido", args=[pk])
                    respuesta = self.client.get(url, {"usuario": self.luz.pk})
                    self.assertNotContains(respuesta, self.primero.codigo, status_code=404)
                    self.assertNotContains(respuesta, self.luz.email, status_code=404)

    def test_las_dos_rutas_de_comprobante_son_de_solo_lectura(self):
        self.client.force_login(self.luz)
        for url in (reverse("comprobante"), self.url):
            self.assertEqual(self.client.post(url).status_code, 405)

    def test_historial_exige_sesion_y_aparece_en_el_menu_al_ingresar(self):
        url = reverse("mis_pedidos")
        self.assertNotContains(self.client.get(reverse("catalogo")), url)
        self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")
        self.client.force_login(self.luz)
        self.assertContains(self.client.get(reverse("catalogo")), url)
        self.assertEqual(self.client.post(url).status_code, 405)

    def test_historial_filtra_por_cuenta_aunque_se_manipulen_los_parametros(self):
        for usuario, propios, ajeno in (
            (self.luz, [self.ultimo, self.primero], self.ajeno),
            (self.sol, [self.ajeno], self.primero),
        ):
            with self.subTest(usuario=usuario.username):
                self.client.force_login(usuario)
                respuesta = self.client.get(reverse("mis_pedidos"), {
                    "usuario": ajeno.usuario_id, "id": ajeno.pk, "codigo": ajeno.codigo,
                })
                self.assertIn("no-store", respuesta["Cache-Control"])
                self.assertQuerySetEqual(respuesta.context["pedidos"], propios)
                self.assertNotContains(respuesta, ajeno.codigo)
                self.assertNotContains(respuesta, reverse("comprobante_pedido", args=[ajeno.pk]))
                for pedido in propios:
                    self.assertContains(respuesta, pedido.codigo)
                    self.assertContains(respuesta, reverse("comprobante_pedido", args=[pedido.pk]))

    def test_orden_por_fecha_y_desempate_por_id(self):
        self.client.force_login(self.luz)
        fecha = self.ultimo.fecha_pedido
        for momento, esperado in (
            (fecha + timedelta(hours=1), [self.primero, self.ultimo]),
            (fecha, [self.ultimo, self.primero]),
        ):
            Pedido.objects.filter(pk=self.primero.pk).update(fecha_pedido=momento)
            respuesta = self.client.get(reverse("mis_pedidos"))
            self.assertQuerySetEqual(respuesta.context["pedidos"], esperado)

    def test_historial_conserva_totales_y_fechas_de_juegos_ocultos(self):
        self.client.force_login(self.luz)
        Juego.objects.update(precio=30000, disponible=False)
        respuesta = self.client.get(reverse("mis_pedidos"))
        fecha = timezone.localtime(self.primero.fecha_pedido).strftime("%d/%m/%Y %H:%M")
        for dato in ("Islas", "2 unidades", "1 unidad", "$39.980 CLP", "$19.990 CLP", fecha):
            self.assertContains(respuesta, dato)
        self.assertNotContains(respuesta, "$30.000 CLP")

    def test_personal_sin_pedidos_ve_el_enlace_al_catalogo(self):
        self.client.force_login(self.personal)
        respuesta = self.client.get(reverse("mis_pedidos"))
        self.assertContains(respuesta, "Todavía no tienes pedidos")
        self.assertContains(respuesta, "Explorar el catálogo")
        self.assertNotContains(respuesta, self.primero.codigo)
        self.assertNotContains(respuesta, self.ajeno.codigo)

    def test_pedido_anterior_sin_cuenta_no_se_vincula_por_correo(self):
        Pedido.objects.filter(pk=self.primero.pk).update(usuario=None, precio_unitario=None)
        self.client.force_login(self.luz)
        self.assertNotContains(self.client.get(reverse("mis_pedidos")), self.primero.codigo)
        self.assertEqual(self.client.get(self.url).status_code, 404)
