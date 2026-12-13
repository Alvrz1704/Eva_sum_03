"""Instalación inicial de la demostración a partir de un archivo limpio de Git."""

import argparse
from contextlib import closing
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3


def preparar(raiz, dominio):
    dominio = dominio.strip().lower()
    etiqueta = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    if len(dominio) > 253 or not re.fullmatch(rf"{etiqueta}(\.{etiqueta})+", dominio):
        raise ValueError("Indica el dominio del panel sin protocolo, puerto ni ruta.")
    entorno = raiz / ".env"
    datos = raiz.parent / "datos-juegomania"
    if entorno.exists() or datos.exists():
        raise ValueError("Ya existe .env o datos-juegomania. Sigue la guía de actualización.")

    origen = raiz / "desarrollo.sqlite3"
    portadas = raiz / "media" / "juegos"
    with closing(sqlite3.connect(origen.as_uri() + "?mode=ro", uri=True)) as db:
        cuentas = db.execute("SELECT username, email FROM auth_user").fetchall()
        esperadas = {"admin", "bodega", "cliente1", "cliente2"}
        if set(cuentas) != {(u, f"{u}@demo.juegomania.invalid") for u in esperadas}:
            raise ValueError("Utiliza la base sintética de la entrega.")
        for tabla in ("django_session", "django_admin_log"):
            if db.execute(f"SELECT 1 FROM {tabla} LIMIT 1").fetchone():
                raise ValueError("La base contiene actividad previa. Usa un archivo limpio de Git.")
        pedidos = db.execute(
            "SELECT u.username, p.correo, p.telefono, p.nombre_cliente FROM Juegomania_pedido p "
            "LEFT JOIN auth_user u ON u.id = p.usuario_id ORDER BY u.username"
        ).fetchall()
        if pedidos != [
            (f"cliente{i}", f"cliente{i}@demo.juegomania.invalid", f"00000000{i}", f"Cliente {i}")
            for i in (1, 1, 2, 2)
        ]:
            raise ValueError("La base contiene pedidos distintos a los de la demostración inicial.")
        imagenes = db.execute("SELECT imagen FROM Juegomania_juego").fetchall()
        if not imagenes or not all(
            Path(nombre).parent == Path("juegos") and (portadas / Path(nombre).name).is_file()
            for nombre, in imagenes
        ):
            raise ValueError("Faltan portadas del catálogo.")

    datos.mkdir(mode=0o700)
    destino = datos / "tienda.sqlite3"
    media = datos / "media"
    shutil.copyfile(origen, destino)
    (media / "juegos").mkdir(parents=True)
    for nombre, in imagenes:
        shutil.copyfile(raiz / "media" / nombre, media / nombre)
    # El modo 0600 protege el archivo desde su creación en el servidor Linux.
    descriptor = os.open(entorno, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as archivo:
        archivo.write(
            f"SECRET_KEY={secrets.token_urlsafe(64)}\nDEBUG=False\n"
            f"ALLOWED_HOSTS={dominio},localhost,127.0.0.1\n"
            f"CSRF_TRUSTED_ORIGINS=https://{dominio}\n"
            f"SQLITE_PATH={destino.as_posix()}\nMEDIA_ROOT={media.as_posix()}\n"
            "STATIC_ROOT=staticfiles\n"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dominio", help="Dominio asignado por el proveedor de la tienda de evaluación")
    opciones = parser.parse_args()
    try:
        preparar(Path(__file__).resolve().parents[1], opciones.dominio)
    except (ValueError, OSError, sqlite3.Error) as error:
        parser.error(str(error))
    print("Entorno privado y copia persistente preparados. Continúa con las migraciones.")
