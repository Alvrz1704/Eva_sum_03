"""Ejecutar desde la raíz con python -m pruebas.stock_concurrente."""

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier

import django
from django.core.management import call_command
from django.db import connections
from django.test import Client
from django.urls import reverse


def probar_compras():
    from django.contrib.auth.models import User
    from Juegomania.models import Categoria, Juego, Pedido

    juego = Juego.objects.create(
        nombre="Rutas", categoria=Categoria.objects.create(nombre="Familiares"),
        precio=15000, stock=1, jugadores="2 a 5", edad_minima=8,
    )
    url = reverse("detalle_juego", args=[juego.pk])
    clientes = [Client(HTTP_HOST="localhost") for _ in range(2)]
    for numero, cliente in enumerate(clientes):
        cliente.force_login(User.objects.create_user(username=f"prueba{numero}"))

    inicio = Barrier(2, timeout=10)

    def comprar(cliente):
        try:
            inicio.wait()
            respuesta = cliente.post(url, {"telefono": "000000000", "cantidad": "1"})
            if respuesta.status_code == 302 and respuesta.url == reverse("comprobante"):
                return "confirmado"
            if respuesta.status_code == 200 and b"agotado" in respuesta.content.lower():
                return "agotado"
            raise AssertionError(f"Respuesta inesperada con estado {respuesta.status_code}")
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as grupo:
        for ronda in range(1, 11):
            Juego.objects.filter(pk=juego.pk).update(stock=1)
            resultados = sorted(grupo.map(comprar, clientes))
            juego.refresh_from_db()
            if resultados != ["agotado", "confirmado"] or juego.stock or Pedido.objects.count() != ronda:
                raise AssertionError(f"Falló la ronda {ronda} de compras simultáneas")
    print("10 rondas correctas. En cada una hubo una venta, un rechazo y cero unidades restantes.")


if __name__ == "__main__":
    # SQLite en archivo permite que cada hilo use su propia conexión, como en desarrollo.
    with TemporaryDirectory() as carpeta:
        base = Path(carpeta) / "concurrencia.sqlite3"
        os.environ.update(
            DJANGO_SETTINGS_MODULE="config.settings", SQLITE_PATH=str(base),
            DEBUG="true", ALLOWED_HOSTS="localhost",
        )
        django.setup()
        if Path(connections["default"].settings_dict["NAME"]) != base:
            raise RuntimeError("La prueba requiere una base temporal aislada.")
        try:
            call_command("migrate", interactive=False, verbosity=0)
            probar_compras()
        finally:
            connections.close_all()
