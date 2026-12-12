import secrets
from urllib.parse import quote

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from .models import Categoria, Juego


class SesionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.credenciales = {"username": "jugadora", "password": secrets.token_urlsafe(24)}
        cls.cuenta = User.objects.create_user(first_name="Sol", **cls.credenciales)
        juego = Juego.objects.create(
            nombre="Viajeros", categoria=Categoria.objects.create(nombre="Aventura"),
            precio=22000, jugadores="2 a 4", edad_minima=10, stock=2,
        )
        cls.detalle = reverse("detalle_juego", args=[juego.pk])
        cls.login_url = reverse("login")
        cls.logout_url = reverse("logout")

    def test_catalogo_y_detalle_publicos_con_menu_de_visitante(self):
        for url in (reverse("catalogo"), self.detalle):
            with self.subTest(url=url):
                respuesta = self.client.get(url)
                self.assertContains(respuesta, "Registrarse")
                self.assertContains(respuesta, "Iniciar sesión")
                self.assertNotContains(respuesta, "Cerrar sesión")
                self.assertNotContains(respuesta, reverse("admin:index"))
        self.assertContains(respuesta, f"{self.login_url}?next={quote(self.detalle, safe='')}")

    def test_login_y_logout_con_csrf_y_menu_segun_sesion(self):
        cliente = Client(enforce_csrf_checks=True)
        self.assertEqual(cliente.post(self.login_url, self.credenciales).status_code, 403)
        cliente.get(self.login_url)
        csrf = cliente.cookies["csrftoken"].value
        datos = self.credenciales | {"csrfmiddlewaretoken": csrf}
        respuesta = cliente.post(self.login_url, datos, follow=True)
        self.assertRedirects(respuesta, reverse("catalogo"))
        self.assertContains(respuesta, "Sol")
        self.assertContains(respuesta, "Cerrar sesión")
        self.assertNotContains(respuesta, "Registrarse")
        self.assertNotContains(respuesta, reverse("admin:index"))
        self.assertEqual(cliente.get(self.logout_url).status_code, 405)
        self.assertEqual(cliente.post(self.logout_url).status_code, 403)
        self.assertIn("_auth_user_id", cliente.session)
        nuevo_csrf = cliente.cookies["csrftoken"].value
        self.assertNotEqual(csrf, nuevo_csrf)
        salida = cliente.post(self.logout_url, {"csrfmiddlewaretoken": nuevo_csrf}, follow=True)
        self.assertRedirects(salida, reverse("catalogo"))
        self.assertNotIn("_auth_user_id", cliente.session)
        self.assertContains(salida, "Iniciar sesión")

    def test_staff_ve_el_panel_y_el_alias_si_falta_el_nombre(self):
        cuenta = User.objects.create_user(username="personal_bodega", is_staff=True)
        self.client.force_login(cuenta)
        respuesta = self.client.get(reverse("catalogo"))
        self.assertContains(respuesta, cuenta.username)
        self.assertContains(respuesta, reverse("admin:index"))

    def test_credenciales_incorrectas_no_revelan_si_la_cuenta_existe(self):
        for usuario in ("jugadora", "inexistente"):
            with self.subTest(usuario=usuario):
                datos = {"username": usuario, "password": secrets.token_urlsafe(16)}
                respuesta = self.client.post(self.login_url, datos)
                self.assertContains(respuesta, "El nombre de usuario o la contraseña son incorrectos.")
                self.assertNotContains(respuesta, datos["password"])
                self.assertNotIn("_auth_user_id", self.client.session)

    def test_retorno_al_juego_incluso_despues_de_un_error(self):
        destino = self.detalle + "?categoria=1&q=viajeros"
        formulario = self.client.get(self.login_url, {"next": destino})
        self.assertEqual(formulario.context["next"], destino)
        fallo = self.client.post(self.login_url, {"next": destino})
        self.assertEqual(fallo.context["next"], destino)
        respuesta = self.client.post(self.login_url, self.credenciales | {"next": destino})
        self.assertRedirects(respuesta, destino)

    def test_registro_desde_el_detalle_vuelve_al_mismo_juego(self):
        clave = secrets.token_urlsafe(24)
        respuesta = self.client.post(reverse("registro"), {
            "username": "nueva", "first_name": "Mar", "email": "mar@example.org",
            "password1": clave, "password2": clave, "next": self.detalle,
        })
        self.assertRedirects(respuesta, self.detalle)

    def test_rechaza_destinos_externos_y_descenso_de_https_a_http(self):
        for destino in ("https://externo.example/", "//externo.example/", "http://testserver/juego/1/"):
            with self.subTest(destino=destino):
                cliente = Client()
                formulario = cliente.get(self.login_url, {"next": destino}, secure=True)
                self.assertEqual(formulario.context["next"], "")
                datos = self.credenciales | {"next": destino}
                respuesta = cliente.post(self.login_url, datos, secure=True)
                self.assertRedirects(respuesta, reverse("catalogo"))

    def test_login_descarta_comprobante_de_sesion_anonima(self):
        sesion = self.client.session
        sesion["ultimo_pedido_id"] = 5
        sesion.save()
        self.client.post(self.login_url, self.credenciales)
        self.assertIn("_auth_user_id", self.client.session)
        self.assertNotIn("ultimo_pedido_id", self.client.session)
