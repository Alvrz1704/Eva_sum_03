import os

from django.conf import settings
from django.test import SimpleTestCase


class EstructuraProyectoTests(SimpleTestCase):
    def test_solo_hay_un_proyecto_django_en_la_raiz(self):
        base = settings.BASE_DIR
        raiz = next(
            (ruta for ruta in [base, *base.parents] if (ruta / ".git").exists()),
            base,
        )
        self.assertEqual(base, raiz, "Ejecuta Django desde la raíz del repositorio.")
        self.assertTrue((raiz / "config" / "wsgi.py").is_file())
        self.assertTrue((raiz / "requirements.txt").is_file())

        proyectos = []
        for carpeta, directorios, archivos in os.walk(raiz):
            directorios[:] = [
                nombre for nombre in directorios
                if not nombre.startswith(".") and nombre not in {"venv", "__pycache__"}
            ]
            if "manage.py" in archivos:
                proyectos.append(os.path.relpath(carpeta, raiz))
        self.assertEqual(proyectos, ["."], "Hay copias adicionales de Django en el repositorio.")
