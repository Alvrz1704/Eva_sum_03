from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from PIL import Image

from Juegomania.models import Juego


class Command(BaseCommand):
    help = "Comprueba los estáticos recopilados y las portadas del catálogo sin modificar archivos."

    def handle(self, *args, **options):
        estaticos = (
            "admin/css/base.css", "admin/css/login.css", "admin/js/core.js",
            "Juegomania/dado.svg", "Juegomania/pedidos_admin.css",
        )
        for recurso in estaticos:
            ruta = Path(settings.STATIC_ROOT) / recurso
            if not ruta.is_file() or not ruta.stat().st_size:
                raise CommandError(f"Falta {recurso}. Ejecuta collectstatic y verifica STATIC_ROOT.")

        juegos = Juego.objects.only("imagen").order_by("pk")
        if not juegos:
            raise CommandError("El catálogo está vacío. Verifica la base de evaluación.")
        for juego in juegos:
            if not juego.imagen or not juego.imagen.name.startswith("juegos/"):
                raise CommandError(f"El juego {juego.pk} requiere una portada en juegos/.")
            try:
                with juego.imagen.open("rb") as archivo, Image.open(archivo) as imagen:
                    imagen.verify()
            except (OSError, SyntaxError, ValueError) as exc:
                raise CommandError(f"Revisa el archivo de imagen del juego {juego.pk}.") from exc

        self.stdout.write(f"Se verificaron {len(estaticos)} estáticos y {len(juegos)} portadas.")
