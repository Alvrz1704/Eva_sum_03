import secrets
from unittest.mock import patch

from django.contrib.auth.models import Group, Permission, User
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from .forms import RegistroForm


class RegistroTests(TestCase):
    def setUp(self):
        self.url = reverse("registro")
        self.clave = secrets.token_urlsafe(24)
        self.datos = {
            "username": "jugadora",
            "first_name": "  Sol  ",
            "email": "  SOL@Example.org  ",
            "password1": self.clave,
            "password2": self.clave,
        }

    def test_registro_normaliza_datos_guarda_hash_e_inicia_sesion(self):
        respuesta = self.client.post(self.url, self.datos, follow=True)
        self.assertRedirects(respuesta, reverse("catalogo"))
        self.assertContains(respuesta, "Tu cuenta se creó correctamente")
        cuenta = User.objects.get()
        self.assertEqual(cuenta.first_name, "Sol")
        self.assertEqual(cuenta.email, "sol@example.org")
        self.assertNotEqual(cuenta.password, self.clave)
        self.assertTrue(cuenta.check_password(self.clave))
        self.assertEqual(respuesta.wsgi_request.user, cuenta)

    def test_no_admite_privilegios_en_el_formulario_publico(self):
        grupo = Group.objects.create(name="Bodega")
        permiso = Permission.objects.get(codename="change_juego")
        datos = self.datos | {
            "is_staff": "on",
            "is_superuser": "on",
            "groups": grupo.pk,
            "user_permissions": permiso.pk,
        }
        self.client.post(self.url, datos)
        cuenta = User.objects.get()
        self.assertFalse(cuenta.is_staff)
        self.assertFalse(cuenta.is_superuser)
        self.assertFalse(cuenta.groups.exists())
        self.assertFalse(cuenta.user_permissions.exists())

    def test_campos_obligatorios_y_errores_de_formato(self):
        for campo, valor in (
            ("username", ""), ("username", "nombre con espacios"),
            ("first_name", "   "), ("email", ""), ("email", "sin-arroba"),
            ("password1", ""), ("password2", ""), ("password2", self.clave + "x"),
        ):
            with self.subTest(campo=campo):
                respuesta = self.client.post(self.url, self.datos | {campo: valor})
                self.assertContains(respuesta, f'id="id_{campo}_error"')
                self.assertIn(campo, respuesta.context["form"].errors)
                self.assertNotContains(respuesta, self.clave)
        self.assertFalse(User.objects.exists())

    def test_rechaza_claves_cortas_numericas_comunes_y_similares(self):
        for clave in ("abc", "7" * 12, "password", self.datos["username"]):
            with self.subTest():
                respuesta = self.client.post(
                    self.url, self.datos | {"password1": clave, "password2": clave}
                )
                self.assertIn("password2", respuesta.context["form"].errors)
        self.assertFalse(User.objects.exists())

    def test_nombre_de_usuario_ya_registrado(self):
        User.objects.create_user(username="jugadora")
        respuesta = self.client.post(self.url, self.datos)
        self.assertIn("username", respuesta.context["form"].errors)
        self.assertEqual(User.objects.count(), 1)

    def test_reconoce_correos_anteriores_sin_distinguir_mayusculas(self):
        User.objects.create_user(username="antigua", email="Sol@example.org")
        for correo in ("Sol@example.org", "sol@EXAMPLE.ORG", "  SOL@example.org "):
            with self.subTest(correo=correo):
                respuesta = self.client.post(self.url, self.datos | {"email": correo})
                self.assertFormError(
                    respuesta.context["form"],
                    "email",
                    "Ya existe una cuenta con este correo electrónico.",
                )
        self.assertEqual(User.objects.count(), 1)

    def test_indice_admite_cuentas_sin_correo_y_protege_escrituras_directas(self):
        User.objects.create_user(username="anterior1")
        User.objects.create_user(username="anterior2")
        User.objects.create_user(username="anterior3", email="sol@example.org")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user(username="otra", email=" SOL@example.org ")
        self.assertEqual(User.objects.count(), 3)

    def test_panel_muestra_el_conflicto_de_correo_sin_modificar_la_cuenta(self):
        personal = User.objects.create_superuser(username="personal", email="sol@example.org")
        otra = User.objects.create_user(username="otra", email="otra@example.org")
        self.client.force_login(personal)
        respuesta = self.client.post(
            reverse("admin:auth_user_change", args=[otra.pk]),
            {"username": otra.username, "email": "SOL@example.org"},
        )
        self.assertContains(respuesta, "Ya existe una cuenta con este correo")
        otra.refresh_from_db()
        self.assertEqual(otra.email, "otra@example.org")

    def test_conflicto_entre_validar_y_guardar_se_muestra_en_el_correo(self):
        validar = RegistroForm.is_valid

        def validar_con_alta_simultanea(formulario):
            valido = validar(formulario)
            if valido:
                User.objects.create_user(username="otra", email="sol@example.org")
            return valido

        with patch.object(RegistroForm, "is_valid", validar_con_alta_simultanea):
            respuesta = self.client.post(self.url, self.datos)
        self.assertContains(respuesta, "Ya existe una cuenta con este correo")
        self.assertEqual(User.objects.get().username, "otra")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_registro_exige_csrf(self):
        cliente = Client(enforce_csrf_checks=True)
        self.assertEqual(cliente.post(self.url, self.datos).status_code, 403)
        self.assertFalse(User.objects.exists())
        self.assertContains(cliente.get(self.url), "csrfmiddlewaretoken")
        datos = self.datos | {"csrfmiddlewaretoken": cliente.cookies["csrftoken"].value}
        self.assertRedirects(cliente.post(self.url, datos), reverse("catalogo"))

    def test_no_redirige_fuera_del_sitio_tras_registrarse(self):
        datos = self.datos | {"next": "https://externo.example.org/"}
        self.assertRedirects(self.client.post(self.url, datos), reverse("catalogo"))

    def test_usuario_autenticado_no_crea_otra_cuenta(self):
        actual = User.objects.create_user(username="actual")
        self.client.force_login(actual)
        self.assertRedirects(self.client.post(self.url, self.datos), reverse("catalogo"))
        self.assertEqual(User.objects.get(), actual)
