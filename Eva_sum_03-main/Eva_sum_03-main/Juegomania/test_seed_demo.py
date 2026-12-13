import os
import secrets
from io import StringIO
from unittest.mock import patch

from django.contrib.auth.models import Group, Permission, User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from .models import Categoria, Juego, Pedido
from .services import crear_pedido


def ejecutar(*opciones, clave=""):
    salida = StringIO()
    with patch.dict(os.environ, {"DEMO_PASSWORD": clave}):
        call_command("seed_demo", *opciones, stdout=salida, stderr=salida)
    if clave and clave in salida.getvalue():
        raise AssertionError("El comando mostró la contraseña de demostración.")


def juego_prueba(nombre, stock, imagen="juegos/La_Isla_Prohibida.jpg", disponible=True):
    categoria, _ = Categoria.objects.get_or_create(nombre="Aventura")
    return Juego.objects.create(
        nombre=nombre, categoria=categoria, precio=12990, jugadores="2 a 4", edad_minima=8,
        stock=stock, imagen=imagen, disponible=disponible,
    )


class ConflictosDemoTests(TestCase):
    def test_falta_clave_revierte_el_grupo_y_no_crea_cuentas(self):
        with self.assertRaisesMessage(CommandError, "DEMO_PASSWORD"):
            ejecutar()
        self.assertFalse(User.objects.exists())
        self.assertFalse(Group.objects.exists())

    def test_desactivar_en_base_vacia_no_crea_nada(self):
        ejecutar("--deactivate")
        self.assertFalse(User.objects.exists())
        self.assertFalse(Group.objects.exists())

    def test_no_se_apropia_de_un_registro_que_imita_a_la_cuenta_de_prueba(self):
        usuario = User.objects.create_user(
            username="admin", first_name="Administración", email="admin@demo.juegomania.invalid"
        )
        for opciones in ((), ("--deactivate",), ("--reset-password",)):
            with self.subTest(opciones=opciones), self.assertRaises(CommandError):
                ejecutar(*opciones, clave=secrets.token_urlsafe(24))
        usuario.refresh_from_db()
        self.assertTrue(usuario.is_active)
        self.assertFalse(usuario.is_staff or usuario.is_superuser or usuario.has_usable_password())
        self.assertFalse(Group.objects.exists())

    def test_correo_normalizado_ocupado_revierte_las_altas_anteriores(self):
        original = User.objects.create_user(
            username="otra_cuenta", email=" CLIENTE2@demo.juegomania.invalid "
        )
        with self.assertRaisesMessage(CommandError, "Conflicto de identidad"):
            ejecutar(clave=secrets.token_urlsafe(24))
        self.assertEqual(list(User.objects.all()), [original])
        self.assertFalse(Group.objects.exists())

    def test_no_concede_permisos_de_un_grupo_distinto(self):
        grupo = Group.objects.create(name="Bodega")
        permiso = Permission.objects.get(content_type__app_label="auth", codename="add_user")
        grupo.permissions.add(permiso)
        with self.assertRaisesMessage(CommandError, "grupo Bodega"):
            ejecutar(clave=secrets.token_urlsafe(24))
        self.assertEqual(list(grupo.permissions.all()), [permiso])
        self.assertFalse(User.objects.exists())

    def test_base_sin_catalogo_orienta_al_operador_y_revierte_cuentas(self):
        with self.assertRaisesMessage(CommandError, "desarrollo.sqlite3"):
            ejecutar(clave=secrets.token_urlsafe(24))
        self.assertFalse(User.objects.exists())
        self.assertFalse(Group.objects.exists())
        self.assertFalse(Juego.objects.exists())
        self.assertFalse(Categoria.objects.exists())

    def test_si_falta_la_cuarta_unidad_revierte_cuentas_pedidos_y_stock(self):
        juego = juego_prueba("Rutas", 3)
        juego_prueba("Sin portada", 20, imagen="juegos/no-existe.jpg")
        juego_prueba("Oculto", 20, disponible=False)
        with self.assertRaisesMessage(CommandError, "Faltan juegos"):
            ejecutar(clave=secrets.token_urlsafe(24))
        self.assertFalse(Pedido.objects.exists())
        self.assertFalse(User.objects.exists())
        self.assertFalse(Group.objects.exists())
        juego.refresh_from_db()
        self.assertEqual(juego.stock, 3)


class CuentasDemoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.rutas = juego_prueba("Rutas", 6)
        cls.viajes = juego_prueba("Viajes", 4, imagen="juegos/Clue.jpg")
        juego_prueba("Agotado", 0)
        juego_prueba("Oculto", 50, disponible=False)
        juego_prueba("Sin imagen", 50, imagen="")
        juego_prueba("Archivo ausente", 50, imagen="juegos/no-existe.jpg")
        cls.clave = secrets.token_urlsafe(24)
        ejecutar(clave=cls.clave)

    def test_cuentas_grupos_y_permisos_de_la_sumativa(self):
        self.assertEqual(User.objects.count(), 4)
        self.assertEqual(User.objects.values("email").distinct().count(), 4)
        self.assertEqual(Group.objects.count(), 1)
        grupo = Group.objects.get(name="Bodega")
        for alias in ("admin", "bodega", "cliente1", "cliente2"):
            with self.subTest(alias=alias):
                usuario = User.objects.get(username=alias)
                self.assertTrue(usuario.is_active)
                self.assertTrue(usuario.first_name and usuario.email.endswith(".invalid"))
                self.assertTrue(usuario.check_password(self.clave))
                self.assertEqual(usuario.is_staff, alias in ("admin", "bodega"))
                self.assertEqual(usuario.is_superuser, alias == "admin")
                self.assertFalse(usuario.user_permissions.exists())
                self.assertEqual(list(usuario.groups.all()), [grupo] if alias == "bodega" else [])
        self.assertEqual(User.objects.get(username="bodega").get_all_permissions(), {
            "Juegomania.view_juego", "Juegomania.change_juego",
            "Juegomania.view_pedido", "Juegomania.change_pedido",
        })

    def test_repetir_no_regenera_claves_ni_duplica_cuentas(self):
        originales = dict(User.objects.values_list("pk", "password"))
        ejecutar()
        ejecutar(clave=secrets.token_urlsafe(24))
        self.assertTrue(dict(User.objects.values_list("pk", "password")) == originales)
        self.assertEqual(Group.objects.count(), 1)

    def test_desactivar_no_borra_y_solo_el_cambio_explicito_reactiva(self):
        pedidos = set(Pedido.objects.values_list("pk", flat=True))
        stock = dict(Juego.objects.values_list("pk", "stock"))
        ejecutar("--deactivate")
        ejecutar("--deactivate")
        ejecutar()
        with self.assertRaisesMessage(CommandError, "DEMO_PASSWORD"):
            ejecutar("--reset-password")
        self.assertEqual(User.objects.filter(is_active=False).count(), 4)
        nueva = secrets.token_urlsafe(24)
        ejecutar("--reset-password", clave=nueva)
        self.assertEqual(User.objects.filter(is_active=True).count(), 4)
        for usuario in User.objects.all():
            self.assertTrue(usuario.check_password(nueva))
        self.assertEqual(set(Pedido.objects.values_list("pk", flat=True)), pedidos)
        self.assertEqual(dict(Juego.objects.values_list("pk", "stock")), stock)

    def test_un_permiso_directo_inesperado_revierte_la_rotacion_de_claves(self):
        cliente = User.objects.get(username="cliente2")
        cliente.user_permissions.add(
            Permission.objects.get(content_type__app_label="auth", codename="change_user")
        )
        with self.assertRaisesMessage(CommandError, "permisos"):
            ejecutar("--reset-password", clave=secrets.token_urlsafe(24))
        self.assertTrue(User.objects.get(username="admin").check_password(self.clave))
        self.assertTrue(cliente.user_permissions.exists())

    def test_dos_pedidos_por_cliente_con_juegos_distintos_e_imagenes_reales(self):
        self.assertEqual(Pedido.objects.count(), 4)
        for alias in ("cliente1", "cliente2"):
            cliente = User.objects.get(username=alias)
            self.assertCountEqual(
                cliente.pedidos.values_list("juego_id", flat=True), [self.rutas.pk, self.viajes.pk]
            )
            for pedido in cliente.pedidos.select_related("juego"):
                self.assertEqual(pedido.cantidad, 1)
                self.assertEqual(pedido.precio_unitario, pedido.juego.precio)
                self.assertEqual(pedido.correo, cliente.email)
        self.assertEqual(Categoria.objects.count(), 1)
        self.assertEqual(dict(Juego.objects.values_list("nombre", "stock")), {
            "Rutas": 4, "Viajes": 2, "Agotado": 0, "Oculto": 50,
            "Sin imagen": 50, "Archivo ausente": 50,
        })
        self.assertFalse(Juego.objects.get(nombre="Oculto").disponible)

    def test_repetir_tras_compra_adicional_no_descuenta_ni_reemplaza_pedidos(self):
        crear_pedido(
            usuario=User.objects.get(username="cliente1"), juego_id=self.rutas.pk,
            cantidad=2, telefono="000000003",
        )
        pedidos = set(Pedido.objects.values_list("pk", flat=True))
        stock = dict(Juego.objects.values_list("pk", "stock"))
        ejecutar()
        self.assertEqual(len(pedidos), 5)
        self.assertEqual(set(Pedido.objects.values_list("pk", flat=True)), pedidos)
        self.assertEqual(dict(Juego.objects.values_list("pk", "stock")), stock)

    def test_solo_completa_el_pedido_faltante_y_conserva_el_historico(self):
        cliente = User.objects.get(username="cliente1")
        antiguo = cliente.pedidos.get(juego=self.viajes)
        Pedido.objects.filter(pk=antiguo.pk).update(usuario=None, precio_unitario=None)
        ejecutar()
        antiguo.refresh_from_db()
        self.assertIsNone(antiguo.usuario)
        self.assertIsNone(antiguo.total)
        self.assertEqual(cliente.pedidos.count(), 2)
        self.assertEqual(Pedido.objects.count(), 5)
        self.viajes.refresh_from_db()
        self.assertEqual(self.viajes.stock, 1)
