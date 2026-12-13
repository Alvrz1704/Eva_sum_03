"""Comprueba por HTTPS las rutas públicas sin enviar credenciales ni crear registros."""

import argparse
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import urlopen


def comprobar(base):
    origen = urlsplit(base)
    if (
        origen.scheme != "https" or not origen.hostname or origen.username is not None
        or origen.path not in ("", "/") or origen.query or origen.fragment
    ):
        raise ValueError("Indica el origen HTTPS de la tienda, sin rutas ni credenciales.")
    base = base.rstrip("/")

    def obtener(ruta, tipo="text/html", estado=200):
        try:
            respuesta = urlopen(base + ruta, timeout=20)
        except HTTPError as error:
            respuesta = error
        with respuesta:
            if respuesta.status != estado or not respuesta.headers.get_content_type().startswith(tipo):
                raise ValueError(f"Revisa {ruta} (HTTP {respuesta.status}).")
            if not respuesta.geturl().startswith(base + "/"):
                raise ValueError(f"Redirección inesperada en {ruta}.")
            datos = respuesta.read()
            if not datos:
                raise ValueError(f"Contenido vacío en {ruta}.")
            return datos

    if b"/registro/" not in obtener("/") or b"csrfmiddlewaretoken" not in obtener("/login/"):
        raise ValueError("El catálogo o el ingreso no corresponden a la versión del taller.")
    for ruta in ("/registro/", "/admin/login/"):
        if b"csrfmiddlewaretoken" not in obtener(ruta):
            raise ValueError(f"Falta el formulario con CSRF en {ruta}.")
    for ruta in ("/mis-pedidos/", "/comprobante/"):
        if b"name=\"password\"" not in obtener(ruta):
            raise ValueError(f"Se esperaba el ingreso al abrir {ruta} sin sesión.")
    for css in ("admin/css/base.css", "admin/css/login.css", "Juegomania/pedidos_admin.css"):
        obtener("/static/" + css, "text/css")
    obtener("/api/pedidos/", "application/json", 401)
    obtener("/api/ruta-inexistente/", "application/json", 404)
    categorias = json.loads(obtener("/api/categorias/", "application/json"))
    juegos = json.loads(obtener("/api/juegos/", "application/json"))
    if not categorias or not juegos:
        raise ValueError("El catálogo público está vacío.")
    for juego in juegos:
        imagen = juego.get("imagen") or ""
        if not juego["disponible"] or not imagen.startswith(base + "/media/juegos/"):
            raise ValueError(f"Disponibilidad o imagen incorrecta en el juego {juego['id']}.")
        obtener(imagen[len(base):], "image/")
    codigo = juegos[0]["id"]
    obtener(f"/juego/{codigo}/")
    obtener(f"/api/juegos/{codigo}/", "application/json")
    print(f"Lectura HTTPS correcta para {len(categorias)} categorías y {len(juegos)} juegos con imagen.")
    print("Queda comprobar las operaciones autenticadas y la persistencia tras recargar el servidor.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origen", help="URL HTTPS del catálogo público")
    try:
        comprobar(parser.parse_args().origen)
    except (ValueError, KeyError, TypeError, URLError, OSError) as error:
        parser.exit(1, f"No se completó la comprobación. {error}\n")
