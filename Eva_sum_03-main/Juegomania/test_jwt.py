import secrets
from datetime import timedelta

from django.contrib.auth.models import User
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken


class AutenticacionJWTTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.clave = secrets.token_urlsafe(24)
        cls.cuenta = User.objects.create_user(username="jugador", password=cls.clave)

    def test_emision_y_renovacion_con_duraciones_de_la_pauta(self):
        respuesta = self.client.post("/api/token/", {
            "username": self.cuenta.username, "password": self.clave,
        }, format="json")
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("no-store", respuesta["Cache-Control"])
        datos = respuesta.json()
        self.assertEqual(set(datos), {"access", "refresh"})
        acceso = AccessToken(datos["access"])
        renovacion = RefreshToken(datos["refresh"])
        self.assertEqual(acceso["exp"] - acceso["iat"], 1800)
        self.assertEqual(renovacion["exp"] - renovacion["iat"], 86400)
        self.assertNotIn("password", acceso.payload)
        self.assertNotIn("_auth_user_id", self.client.session)
        acceso.set_exp(lifetime=timedelta(minutes=-1))
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {acceso}")
        resultado = self.client.post(
            "/api/token/refresh/", {"refresh": datos["refresh"]}, format="json"
        )
        self.assertEqual(resultado.status_code, 200)
        nuevo = AccessToken(resultado.json()["access"])
        self.assertNotEqual(nuevo["jti"], acceso["jti"])
        self.assertEqual(nuevo["user_id"], acceso["user_id"])

    def test_credenciales_invalidas_o_cuenta_inactiva(self):
        for clave in (secrets.token_urlsafe(), self.clave):
            if clave == self.clave:
                User.objects.filter(pk=self.cuenta.pk).update(is_active=False)
            respuesta = self.client.post("/api/token/", {
                "username": self.cuenta.username, "password": clave,
            }, format="json")
            self.assertEqual(respuesta.status_code, 401)
            self.assertNotIn("access", respuesta.json())

    def test_refresh_rechaza_tokens_invalidos_vencidos_o_de_acceso(self):
        vencido = RefreshToken.for_user(self.cuenta)
        vencido.set_exp(lifetime=timedelta(minutes=-1))
        for valor in ("invalido", str(vencido), str(AccessToken.for_user(self.cuenta))):
            respuesta = self.client.post("/api/token/refresh/", {"refresh": valor}, format="json")
            self.assertEqual(respuesta.status_code, 401)
            self.assertNotIn("access", respuesta.json())

    def test_pedidos_exige_token_de_acceso_vigente_y_firma_valida(self):
        acceso = AccessToken.for_user(self.cuenta)
        vencido = AccessToken.for_user(self.cuenta)
        vencido.set_exp(lifetime=timedelta(minutes=-1))
        firma_incorrecta = str(acceso).rsplit(".", 1)[0] + ".YWJj"
        for token in ("invalido", firma_incorrecta, vencido, RefreshToken.for_user(self.cuenta)):
            self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
            self.assertEqual(self.client.get("/api/pedidos/").status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {acceso}")
        respuesta = self.client.get("/api/pedidos/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("no-store", respuesta["Cache-Control"])
