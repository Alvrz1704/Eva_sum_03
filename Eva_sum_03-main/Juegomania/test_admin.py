from tempfile import TemporaryDirectory

from django.conf import settings
from django.contrib.auth.models import Group, Permission, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .models import Categoria, Juego, Pedido
from .services import crear_pedido


class PanelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        grupo = Group.objects.create(name="Bodega")
        grupo.permissions.set(Permission.objects.filter(
            content_type__app_label="Juegomania",
            codename__in=("view_juego", "change_juego", "view_pedido", "change_pedido"),
        ))
        cls.bodega = User.objects.create_user(username="personal", is_staff=True)
        cls.bodega.groups.add(grupo)
        cls.admin = User.objects.create_user(username="admin_prueba", is_staff=True, is_superuser=True)
        cls.cliente = User.objects.create_user(
            username="jugadora", first_name="Luz", email="luz@example.org"
        )
        cls.juego = Juego.objects.create(
            nombre="Rutas", categoria=Categoria.objects.create(nombre="Familiares"),
            precio=19990, jugadores="2 a 5", edad_minima=8, stock=5,
        )
        cls.pedido = crear_pedido(
            usuario=cls.cliente, juego_id=cls.juego.pk, telefono="000000001", cantidad=2
        )
        cls.lista = reverse("admin:Juegomania_pedido_changelist")
        cls.edicion = reverse("admin:Juegomania_pedido_change", args=[cls.pedido.pk])

    def test_bodega_busca_por_cuenta_codigo_juego_y_datos_del_comprador(self):
        self.client.force_login(self.bodega)
        Juego.objects.update(precio=10000)
        self.assertRedirects(
            self.client.get("/favicon.ico"), settings.STATIC_URL + "Juegomania/dado.svg",
            fetch_redirect_response=False,
        )
        for consulta in ("jugadora", self.pedido.codigo, "Rutas", "Luz", "luz@example.org"):
            with self.subTest(consulta=consulta):
                respuesta = self.client.get(self.lista, {"q": consulta})
                self.assertContains(respuesta, self.pedido.codigo)
                self.assertContains(respuesta, self.cliente.username)
                self.assertContains(respuesta, "Juegomania/pedidos_admin.css")
                self.assertContains(respuesta, "$39.980 CLP")
        self.assertNotContains(self.client.get(self.lista, {"q": "ausente"}), self.pedido.codigo)

    def test_el_panel_distingue_pedidos_sin_cuenta_ni_precio_historico(self):
        Pedido.objects.update(usuario=None, precio_unitario=None)
        self.client.force_login(self.bodega)
        respuesta = self.client.get(self.lista)
        self.assertContains(respuesta, self.pedido.codigo)
        self.assertContains(respuesta, "Sin registro")
        self.assertContains(respuesta, "Sin precio registrado")
        self.assertNotContains(respuesta, "$39.980 CLP")

    def test_bodega_corrige_solo_el_telefono_y_no_modifica_el_stock(self):
        self.client.force_login(self.bodega)
        self.assertFalse(self.bodega.is_superuser)
        formulario = self.client.get(self.edicion).context["adminform"].form
        self.assertEqual(list(formulario.fields), ["telefono"])
        datos = {
            "telefono": " 000000002 ", "cantidad": 4, "codigo": "OTRO",
            "usuario": self.bodega.pk, "precio_unitario": 1, "nombre_cliente": "Cambio",
            "correo": "otro@example.org", "juego": 999, "_save": "Guardar",
        }
        respuesta = self.client.post(self.edicion, datos)
        self.assertRedirects(respuesta, self.lista)
        self.pedido.refresh_from_db()
        self.juego.refresh_from_db()
        self.assertEqual(self.pedido.telefono, "000000002")
        self.assertEqual(self.pedido.usuario, self.cliente)
        self.assertEqual(self.pedido.nombre_cliente, "Luz")
        self.assertEqual(self.pedido.correo, self.cliente.email)
        self.assertNotEqual(self.pedido.codigo, "OTRO")
        self.assertEqual(self.pedido.juego, self.juego)
        self.assertEqual(self.pedido.cantidad, 2)
        self.assertEqual(self.pedido.total, 39980)
        self.assertEqual(self.juego.stock, 3)

    def test_panel_bloquea_altas_y_borrado_individual_y_masivo_de_pedidos(self):
        for usuario in (self.bodega, self.admin):
            with self.subTest(cuenta=usuario.username):
                self.client.force_login(usuario)
                alta = reverse("admin:Juegomania_pedido_add")
                borrar = reverse("admin:Juegomania_pedido_delete", args=[self.pedido.pk])
                self.assertEqual(self.client.post(alta, {"telefono": "000000000"}).status_code, 403)
                self.assertEqual(self.client.post(borrar, {"post": "yes"}).status_code, 403)
                self.assertNotContains(self.client.get(self.lista), "delete_selected")
                self.client.post(self.lista, {
                    "action": "delete_selected", "_selected_action": self.pedido.pk, "post": "yes",
                })
                self.assertTrue(Pedido.objects.filter(pk=self.pedido.pk).exists())

    def test_bodega_puede_editar_juegos_pero_no_administrar_usuarios_ni_crear_juegos(self):
        self.client.force_login(self.bodega)
        editar = reverse("admin:Juegomania_juego_change", args=[self.juego.pk])
        self.assertEqual(self.client.get(editar).status_code, 200)
        for nombre in ("auth_user_changelist", "Juegomania_juego_add", "Juegomania_categoria_add"):
            self.assertEqual(self.client.get(reverse("admin:" + nombre)).status_code, 403)

    def test_cliente_sin_acceso_al_panel(self):
        self.client.force_login(self.cliente)
        self.assertRedirects(
            self.client.get(self.lista), f"{reverse('admin:login')}?next={self.lista}",
            fetch_redirect_response=False,
        )

    def test_del_alta_en_el_panel_a_la_compra_y_el_comprobante(self):
        portada = settings.BASE_DIR / "media" / "juegos" / "La_Isla_Prohibida.jpg"
        with TemporaryDirectory() as carpeta, self.settings(MEDIA_ROOT=carpeta):
            self.client.force_login(self.admin)
            alta = self.client.post(reverse("admin:Juegomania_categoria_add"), {"nombre": "Aventura"})
            self.assertEqual(alta.status_code, 302)
            categoria = Categoria.objects.get(nombre="Aventura")
            datos = {
                "nombre": "Senderos", "categoria": categoria.pk, "jugadores": "2 a 4",
                "edad_minima": 8, "stock": 6, "precio": 12000, "disponible": "on",
            }
            imagen = SimpleUploadedFile("caja.jpg", portada.read_bytes(), content_type="image/jpeg")
            alta = self.client.post(reverse("admin:Juegomania_juego_add"), datos | {"imagen": imagen})
            self.assertEqual(alta.status_code, 302)
            juego = Juego.objects.get(nombre="Senderos")
            self.assertTrue(juego.imagen.storage.exists(juego.imagen.name))
            self.client.force_login(self.bodega)
            editar = reverse("admin:Juegomania_juego_change", args=[juego.pk])
            cambio = self.client.post(editar, datos | {"precio": 14500, "stock": 3})
            self.assertEqual(cambio.status_code, 302)
            self.client.force_login(self.cliente)
            catalogo = self.client.get(reverse("catalogo"), {"categoria": categoria.pk})
            self.assertContains(catalogo, "Senderos")
            self.assertContains(catalogo, juego.imagen.url)
            detalle = reverse("detalle_juego", args=[juego.pk])
            compra = self.client.post(detalle, {"telefono": "000000000", "cantidad": 2}, follow=True)
            self.assertContains(compra, "$29.000 CLP")
            juego.refresh_from_db()
            self.assertEqual(juego.stock, 1)
            pedido = Pedido.objects.get(juego=juego)
            self.assertContains(self.client.get(reverse("mis_pedidos")), pedido.codigo)
