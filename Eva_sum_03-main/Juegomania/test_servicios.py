from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import Categoria, Juego, Pedido
from .services import crear_pedido


class ServicioPedidosTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cuenta = User.objects.create_user(username="luz", email="luz@example.org")
        cls.juego = Juego.objects.create(
            nombre="Islas", categoria=Categoria.objects.create(nombre="Estrategia"),
            precio=12000, stock=3, jugadores="2 a 5", edad_minima=8,
        )

    def comprar(self, **cambios):
        datos = {
            "usuario": self.cuenta, "juego_id": self.juego.pk,
            "cantidad": 2, "telefono": "  +56900000000  ",
        }
        return crear_pedido(**(datos | cambios))

    def verificar_rechazo(self, **cambios):
        stock = self.juego.stock
        with self.assertRaises(ValidationError):
            self.comprar(**cambios)
        self.juego.refresh_from_db()
        self.assertEqual(self.juego.stock, stock)
        self.assertFalse(Pedido.objects.exists())

    def test_los_datos_de_la_cuenta_y_el_precio_provienen_de_la_base(self):
        self.cuenta.first_name = "Nombre sin guardar"
        self.cuenta.email = "otro@example.org"
        Juego.objects.update(precio=12500)
        pedido = self.comprar()
        self.assertEqual(pedido.nombre_cliente, "luz")
        self.assertEqual(pedido.correo, "luz@example.org")
        self.assertEqual(pedido.telefono, "+56900000000")
        self.assertEqual(pedido.total, 25000)
        self.juego.refresh_from_db()
        self.assertEqual(self.juego.stock, 1)

    def test_rechaza_cuentas_invalidas(self):
        for usuario in (None, AnonymousUser(), User(), User(pk=self.cuenta.pk)):
            self.verificar_rechazo(usuario=usuario)
        User.objects.filter(pk=self.cuenta.pk).update(is_active=False)
        self.verificar_rechazo()
        User.objects.filter(pk=self.cuenta.pk).delete()
        self.verificar_rechazo()

    def test_entero_estricto_y_limite_aunque_haya_stock(self):
        self.juego.stock = 20
        self.juego.save()
        for valor in (None, True, 1.0, 1.5, "1", -1, 0, 6):
            with self.subTest(cantidad=valor):
                self.verificar_rechazo(cantidad=valor)

    def test_telefono_invalido(self):
        for valor in (None, 123, "", "   ", "9" * 21, "123\x00"):
            with self.subTest(telefono=valor):
                self.verificar_rechazo(telefono=valor)

    def test_juego_inexistente_oculto_o_sin_stock_suficiente(self):
        for valor in (None, True, "abc", 0, 2**80, self.juego.pk + 1):
            with self.subTest(juego_id=valor):
                self.verificar_rechazo(juego_id=valor)
        self.verificar_rechazo(cantidad=4)
        self.juego.disponible = False
        self.juego.save()
        self.verificar_rechazo()
        self.juego.disponible = True
        self.juego.stock = 0
        self.juego.save()
        self.verificar_rechazo()
