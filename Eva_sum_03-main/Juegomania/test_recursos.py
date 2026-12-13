from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from .models import Categoria, Juego


class RecursosTests(TestCase):
    def test_archivos_reales_con_debug_desactivado(self):
        with TemporaryDirectory() as carpeta, self.settings(
            DEBUG=False, STATIC_ROOT=Path(carpeta), MEDIA_ROOT=settings.BASE_DIR / "media",
        ):
            with self.assertRaisesMessage(CommandError, "collectstatic"):
                call_command("comprobar_recursos")
            call_command("collectstatic", interactive=False, verbosity=0)
            with self.assertRaisesMessage(CommandError, "catálogo está vacío"):
                call_command("comprobar_recursos")
            juego = Juego.objects.create(
                nombre="Islas", categoria=Categoria.objects.create(nombre="Familiares"),
                jugadores="2 a 4", edad_minima=6, stock=0, precio=13990,
                imagen="juegos/La_Isla_Prohibida.jpg",
            )
            salida = StringIO()
            call_command("comprobar_recursos", stdout=salida)
            self.assertIn("5 estáticos", salida.getvalue())
            Juego.objects.filter(pk=juego.pk).update(imagen="juegos/no-existe.jpg", disponible=False)
            with self.assertRaisesMessage(CommandError, f"juego {juego.pk}"):
                call_command("comprobar_recursos")
