from django.db import migrations
from django.db.models import Count
from django.db.models.functions import Lower, Trim


def comprobar_correos(apps, schema_editor):
    usuarios = apps.get_model("auth", "User").objects.using(schema_editor.connection.alias)
    repetidos = (
        usuarios.annotate(correo=Lower(Trim("email")))
        .exclude(correo="")
        .values("correo")
        .annotate(cantidad=Count("pk"))
        .filter(cantidad__gt=1)
    )
    if repetidos.exists():
        raise RuntimeError(
            "Hay cuentas con correos repetidos. Revísalas antes de aplicar la migración."
        )


class Migration(migrations.Migration):
    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
        ("Juegomania", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(comprobar_correos, migrations.RunPython.noop),
        # User pertenece a Django. Mantenemos su modelo y admitimos cuentas antiguas sin correo.
        migrations.RunSQL(
            sql="""
                CREATE UNIQUE INDEX juegomania_correo_unico
                ON auth_user (LOWER(TRIM(email)))
                WHERE TRIM(email) <> '';
            """,
            reverse_sql="DROP INDEX juegomania_correo_unico;",
        ),
    ]
