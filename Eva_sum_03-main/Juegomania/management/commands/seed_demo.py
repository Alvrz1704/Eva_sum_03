from django.contrib.auth.models import Group, Permission, User
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.db.models.functions import Lower, Trim

from config.settings import env
from Juegomania.models import Juego
from Juegomania.services import crear_pedido


CUENTAS = {
    "admin": "Administración",
    "bodega": "Bodega",
    "cliente1": "Cliente 1",
    "cliente2": "Cliente 2",
}
PERMISOS_BODEGA = {"view_juego", "change_juego", "view_pedido", "change_pedido"}
TELEFONOS_DEMO = {"cliente1": "000000001", "cliente2": "000000002"}


def preparar_bodega(desactivar):
    try:
        grupo = Group.objects.get(name__iexact="Bodega")
    except Group.DoesNotExist:
        grupo = None
    except Group.MultipleObjectsReturned:
        raise CommandError("Existen varios grupos con el nombre Bodega.") from None
    if grupo is None and desactivar:
        return None
    permisos = Permission.objects.filter(
        content_type__app_label="Juegomania", codename__in=PERMISOS_BODEGA
    )
    ids = set(permisos.values_list("pk", flat=True))
    if len(ids) != len(PERMISOS_BODEGA):
        raise CommandError("Faltan permisos de Juego Manía. Ejecuta migrate antes de seed_demo.")
    if grupo is None:
        grupo = Group.objects.create(name="Bodega")
        grupo.permissions.set(permisos)
    elif grupo.name != "Bodega" or set(grupo.permissions.values_list("pk", flat=True)) != ids:
        raise CommandError("El grupo Bodega existente no coincide con los permisos de la pauta.")
    return grupo


def preparar_cuenta(alias, nombre, grupo, clave, reiniciar, desactivar):
    datos = {
        "username": alias,
        "email": f"{alias}@demo.juegomania.invalid",
        "first_name": nombre,
        # El registro público no permite establecer este marcador.
        "last_name": "Demostración",
        "is_staff": alias in ("admin", "bodega"),
        "is_superuser": alias == "admin",
    }
    coincidencias = User.objects.annotate(
        alias_normalizado=Lower(Trim("username")), correo_normalizado=Lower(Trim("email"))
    ).filter(Q(alias_normalizado=alias) | Q(correo_normalizado=datos["email"]))
    if not coincidencias:
        if desactivar:
            return None
        if not clave:
            raise CommandError("Define DEMO_PASSWORD para crear las cuentas de demostración.")
        usuario = User.objects.create_user(password=clave, **datos)
        if grupo:
            usuario.groups.add(grupo)
        return usuario

    usuario = coincidencias[0]
    if len(coincidencias) != 1 or any(
        getattr(usuario, campo) != valor for campo, valor in datos.items()
    ):
        raise CommandError(f"Conflicto de identidad en {alias}. No se modificaron las cuentas.")
    if (
        (alias == "bodega" and grupo is None)
        or usuario.user_permissions.exists()
        or list(usuario.groups.all()) != ([grupo] if grupo else [])
    ):
        raise CommandError(f"Los permisos existentes de {alias} no coinciden con la demostración.")

    if desactivar and usuario.is_active:
        usuario.is_active = False
        usuario.save(update_fields=["is_active"])
    elif reiniciar:
        usuario.set_password(clave)
        usuario.is_active = True
        usuario.save(update_fields=["password", "is_active"])
    return usuario


def completar_pedidos(cliente):
    # Toda compra previa cuenta para el mínimo, incluso si el juego se agotó después.
    usados = list(cliente.pedidos.values_list("juego_id", flat=True)[:2])
    faltantes = 2 - len(usados)
    for _ in range(faltantes):
        juegos = Juego.objects.filter(disponible=True, stock__gt=0).order_by("-stock", "pk")
        # Priorizar juegos distintos y, entre ellos, los que tienen más unidades.
        for juego in sorted(juegos, key=lambda juego: juego.pk in usados):
            if juego.imagen and juego.imagen.storage.exists(juego.imagen.name):
                break
        else:
            raise CommandError(
                "Faltan juegos disponibles con stock e imagen en disco. Para una instalación "
                "nueva utiliza una copia de desarrollo.sqlite3 y la carpeta media/juegos."
            )
        try:
            crear_pedido(
                usuario=cliente, juego_id=juego.pk, cantidad=1,
                telefono=TELEFONOS_DEMO[cliente.username],
            )
        except (ValidationError, IntegrityError):
            raise CommandError(
                "No se pudo registrar el pedido. Revisa el stock y la cuenta del cliente."
            ) from None
        usados.append(juego.pk)
    return faltantes


class Command(BaseCommand):
    help = "Prepara las cuentas de evaluación y completa dos pedidos por cliente activo."

    def add_arguments(self, parser):
        opciones = parser.add_mutually_exclusive_group()
        opciones.add_argument(
            "--reset-password", action="store_true",
            help="Cambia la contraseña de las cuentas de demostración con DEMO_PASSWORD y las reactiva.",
        )
        opciones.add_argument(
            "--deactivate", action="store_true",
            help="Desactiva las cuentas de demostración existentes sin crear otras ni borrar datos.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        desactivar = options["deactivate"]
        reiniciar = options["reset_password"]
        if desactivar and reiniciar:
            raise CommandError("Usa --deactivate o --reset-password por separado.")
        clave = env("DEMO_PASSWORD")
        if reiniciar and not clave:
            raise CommandError("Define DEMO_PASSWORD para cambiar las contraseñas.")

        bodega = preparar_bodega(desactivar)
        cuentas = {}
        for alias, nombre in CUENTAS.items():
            grupo = bodega if alias == "bodega" else None
            cuentas[alias] = preparar_cuenta(alias, nombre, grupo, clave, reiniciar, desactivar)

        if desactivar:
            self.stdout.write("Cuentas de demostración desactivadas.")
            return

        creados = 0
        for alias in TELEFONOS_DEMO:
            if cuentas[alias].is_active:
                creados += completar_pedidos(cuentas[alias])
        self.stdout.write(f"Cuentas de demostración verificadas. Pedidos creados: {creados}.")
