import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from django.conf import settings
from django.test import SimpleTestCase
from dotenv import dotenv_values

from despliegue.preparar import preparar


class InstalacionTests(SimpleTestCase):
    def test_instalacion_separa_los_datos_y_rechaza_sobrescritura(self):
        with TemporaryDirectory() as carpeta:
            raiz = Path(carpeta) / "juegomania"
            raiz.mkdir()
            shutil.copyfile(settings.BASE_DIR / "desarrollo.sqlite3", raiz / "desarrollo.sqlite3")
            shutil.copytree(settings.BASE_DIR / "media" / "juegos", raiz / "media" / "juegos")
            preparar(raiz, "tienda.example.org")
            datos = raiz.parent / "datos-juegomania"
            valores = dotenv_values(raiz / ".env")
            self.assertEqual(valores["DEBUG"], "False")
            self.assertGreaterEqual(len(valores["SECRET_KEY"]), 50)
            self.assertEqual(valores["CSRF_TRUSTED_ORIGINS"], "https://tienda.example.org")
            self.assertEqual(Path(valores["SQLITE_PATH"]), datos / "tienda.sqlite3")
            self.assertEqual(Path(valores["MEDIA_ROOT"]), datos / "media")
            self.assertTrue((datos / "media/juegos/Dominó.png").is_file())
            with self.assertRaisesMessage(ValueError, "actualización"):
                preparar(raiz, "tienda.example.org")
            self.assertTrue(valores == dotenv_values(raiz / ".env"))

    def test_dominio_invalido_no_crea_datos(self):
        with TemporaryDirectory() as carpeta:
            raiz = Path(carpeta) / "juegomania"
            for dominio in ("", "https://tienda.example.org", "*", "ejemplo.org/ruta", "a.b,c.d"):
                with self.assertRaisesMessage(ValueError, "dominio"):
                    preparar(raiz, dominio)
            self.assertEqual(list(Path(carpeta).iterdir()), [])
