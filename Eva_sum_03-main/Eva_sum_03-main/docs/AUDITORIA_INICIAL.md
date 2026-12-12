# Cafetería Fiores · Auditoría inicial

**Etapa 0 · 12 de diciembre de 2026 · TI3041, Evaluación Sumativa N.º 4**

Esta revisión describe la versión de Juego Manía recibida antes de transformar la aplicación. Los resultados corresponden al commit `fcca847`.

## Historial y datos que deben protegerse

La carpeta que contenía `manage.py` llegó sin `.git`. Se compararon los nombres y el contenido de los 39 archivos locales con [la versión original de Alvrz1704/Eva_sum_03](https://github.com/Alvrz1704/Eva_sum_03/tree/fcca84799522712f3eaaa040994570db687846a1). Todos coincidieron byte por byte. Se recuperaron los 11 commits originales sin reemplazar archivos. La rama local `main` conserva la base y `fiores` es la rama de trabajo. No se configuraron remotos.

**No publicar esta rama con su historial completo.** El historial contiene una clave de Django y varias versiones de `db.sqlite3`. Un commit posterior que deje de rastrear la base y quite la clave no las elimina de los commits anteriores. Para compartir el trabajo sin redistribuir esos datos, se pueden exportar únicamente los cambios revisados de Fiores sobre una base saneada. El historial original se conserva localmente.

| Hallazgo | Evidencia en la versión inicial | Acción pendiente |
| --- | --- | --- |
| Clave expuesta | `config/settings.py` contiene una clave literal, `DEBUG=True` y `ALLOWED_HOSTS=[]`. | Generar una clave nueva por entorno, retirar la anterior y rotarla donde se haya usado. |
| Base rastreada por Git | SQLite contiene 5 categorías, 15 juegos, 5 pedidos con datos de contacto, 2 usuarios y 1 sesión. | Conservar el archivo local, retirarlo del índice y aislar los datos antiguos de la demostración. |
| Exclusiones insuficientes | `.gitignore` solo cubre `venv` y `__pycache__`. No se encontró ningún `.env` versionado. | Excluir secretos locales, bases, entornos y archivos generados. Conservar los ejemplos sin credenciales. |

La revisión de SQLite utilizó solo lectura y consultas agregadas. `PRAGMA quick_check` devolvió `ok`. El SHA-256 del archivo coincidió antes y después de las comprobaciones.

## Aplicación recibida

| Área | Implementación comprobada |
| --- | --- |
| Proyecto | `manage.py` inicia `config`, con ASGI, WSGI, SQLite y la aplicación `Juegomania`. Ya usa `es-cl`, `America/Santiago` y `USE_TZ=True`. |
| Modelos | `Juegomania/models.py` y `Juegomania/migrations/0001_initial.py` definen `Categoria` con nombre único, `Juego` con precio entero y stock, y `Pedido` con un juego, cantidad y datos de contacto. Las dos claves foráneas usan `CASCADE`. |
| Catálogo | `catalogo_view` en `/` filtra juegos disponibles por nombre y categoría. `formatear_clp` presenta los precios en pesos chilenos. |
| Compra | `detalle_juego_view` en `/juego/<int:juego_id>/` admite de 1 a 5 unidades. Guarda el stock antes de crear el pedido, sin transacción ni bloqueo de filas. |
| Comprobante | `comprobante_view` en `/comprobante/` busca el último pedido por sesión y usa el precio actual. La plantilla muestra el ID, aunque el modelo genera un código propio. |
| Administración | `config/urls.py` expone `/admin/`. `Juegomania/admin.py` registra los tres modelos con listados y búsqueda. |
| Interfaz | Cuatro plantillas en `Juegomania/templates/Juegomania/`, Bootstrap y Font Awesome por CDN, 16 imágenes en `media/juegos/`. No hay carpeta propia de estáticos, API, aplicación React ni `package.json`. |
| Documentación y pruebas | `USO_IA.md` conserva la declaración original. No se encontró README ni licencia en la copia. `Juegomania/tests.py` carece de casos de prueba. |

Además, el formulario usa CSRF, pero la vista convierte la cantidad a entero sin manejar una entrada inválida. El filtro de categoría tampoco valida el identificador. La plantilla de detalle consulta `juego.descripcion`, campo que el modelo no define.

## Verificaciones realizadas

Se usaron entornos virtuales temporales fuera del repositorio. Las pruebas de escritura se ejecutaron con SQLite en memoria, datos sintéticos y una clave efímera. La evaluación de la configuración de despliegue se hizo sobre los ajustes originales.

| Comprobación | Resultado |
| --- | --- |
| Git | `git fsck --full --no-dangling` sin errores. El árbol de trabajo estaba limpio tras recuperar el historial. |
| Dependencias originales | `pip install -r requirements.txt` y `pip check` correctos en Python 3.13.7. |
| Django 6.1.3 | `check` sin incidencias. `makemigrations --check --dry-run` sin cambios. |
| Migraciones | Se aplicaron las 19 migraciones en memoria. En la base recibida, `showmigrations` confirmó `Juegomania.0001_initial` y `migrate --plan` indicó que no había operaciones pendientes. |
| Pruebas existentes | El comando `test` descubrió 0 pruebas. Las comprobaciones siguientes fueron ensayos de auditoría, fuera de la suite. |
| Navegación y compra | Catálogo y detalle devolvieron 200. Sin pedido, el comprobante redirigió al catálogo. Se rechazaron 6 unidades. Una compra de 2 dejó 6 de las 8 unidades iniciales. |
| Precio histórico | Al subir el precio unitario de $1.500 a $2.000, el mismo comprobante pasó de $3.000 a $4.000. |
| Fallo de escritura | Se simuló un `IntegrityError` en `Pedido.objects.create` durante una segunda compra de 2 unidades. El stock pasó de 6 a 4 y siguió existiendo un solo pedido. No se comprobó concurrencia en PostgreSQL. |
| Despliegue | `check --deploy` falló con `mail.E001` por el backend de correo de consola. Hubo 7 advertencias sobre HSTS, HTTPS, clave, cookies de sesión y CSRF, depuración y hosts permitidos. |

## Versiones y decisiones para las siguientes etapas

El equipo tenía Git 2.51.2, Python 3.13.7, Django global 5.2.5, Node.js 24.17.0 y npm 11.13.0. No se encontró `psql` en el PATH. El archivo `requirements.txt` está en UTF-16 LE y fija Django 6.1.3, asgiref 3.13.0, Pillow 13.0.0, sqlparse 0.6.1 y tzdata 2026.6.

Se probaron DRF 3.18.3, SimpleJWT 5.5.1 y PyJWT 2.15.1 con dos versiones de Django. En ambas, `pip check` fue satisfactorio y se pudo generar y validar un token efímero en memoria. Esto comprueba las bibliotecas. Los endpoints de autenticación siguen pendientes.

| Django | Resultado de compatibilidad |
| --- | --- |
| 6.1.3 original | Sin cambios de migraciones. [DRF](https://pypi.org/project/djangorestframework/) declara compatibilidad con 6.1. Los clasificadores de [SimpleJWT 5.5.1](https://pypi.org/project/djangorestframework-simplejwt/5.5.1/) llegan a Django 5.2. |
| 5.2.20 LTS | Con los ajustes originales, tres avisos `models.W042` y una propuesta de alterar los tres identificadores. Al probar `DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"` solo en memoria, desaparecieron los avisos y los cambios propuestos. |

Para la etapa 1 se recomienda [Django 5.2 LTS](https://www.djangoproject.com/download/) con `BigAutoField` explícito por su compatibilidad declarada con ambas bibliotecas y con la migración existente. Esta etapa no modificó las dependencias del proyecto.

Conviene conservar la identidad de la aplicación y su migración inicial al reorganizar Django. Los datos de juegos y compradores deben permanecer separados del catálogo de la cafetería. Las pruebas futuras de pedidos deberán verificar la conservación del precio, el rollback ante fallos y la concurrencia con PostgreSQL.
