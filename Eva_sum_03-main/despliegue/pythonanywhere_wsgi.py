"""Contenido del archivo WSGI que se edita desde la pestaña Web de PythonAnywhere."""

import os
from pathlib import Path
import sys

proyecto = Path.home() / "juegomania"
if not (proyecto / "manage.py").is_file() or not (proyecto / ".env").is_file():
    raise RuntimeError("Verifica la raíz de Juego Manía y el archivo .env del alojamiento.")
sys.path.insert(0, str(proyecto))
os.environ["DEBUG"] = "False"
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"

from config.wsgi import application
