# Juegomania

Tienda de juegos de mesa del **Taller Final de Programación Back End TI3041 de INACAP**. Permite buscar juegos, registrarse, comprar de una a cinco unidades de un juego y consultar los comprobantes propios. El personal gestiona el catálogo y revisa las ventas desde el panel de Django.

- **Integrantes** · Pendientes de confirmación. Completar con los nombres reales antes de entregar.
- **Proyecto original** · [Alvrz1704/Eva_sum_03](https://github.com/Alvrz1704/Eva_sum_03), correspondiente a la Sumativa 3.
- **URL pública** · Pendiente de verificar en el servidor. La dirección local solo funciona mientras se ejecuta Django en el equipo.

La web usa plantillas de Django, Bootstrap y sesiones con protección CSRF. La API entrega JSON y usa JWT para las operaciones privadas. Ambas interfaces llaman a [`crear_pedido`](Juegomania/services.py), que comprueba el stock, lo descuenta y guarda la compra en una sola transacción. Cada pedido conserva el precio unitario de ese momento en pesos chilenos.

## Instalación local en Windows

Se necesita Python 3.13 con `pip`, PowerShell y la versión integrada del taller. El entorno probado usa Django 5.2.20, Django REST Framework 3.18.3, SimpleJWT 5.5.1, SQLite, Pillow y python-dotenv. Las versiones están fijadas en [requirements.txt](requirements.txt).

Trabaja en la carpeta que contiene `manage.py`, `config/`, `Juegomania/`, `media/` y `desarrollo.sqlite3`. Si aparecen dos proyectos anidados o falta `Juegomania/api/`, revisa la [guía de despliegue](docs/DESPLIEGUE.md) antes de continuar. Las cargas antiguas de GitHub contienen copias incompletas.

### 1. Crear y activar el entorno

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
```

Si PowerShell bloquea la activación, sustituye `python` por `.\.venv\Scripts\python.exe` en los comandos posteriores.

### 2. Preparar la configuración privada y la base local

Este bloque crea `.env` desde [`.env.example`](.env.example), genera una clave privada sin mostrarla y copia la base de demostración. Conserva los archivos locales si ya existen.

```powershell
@'
from pathlib import Path
import secrets

if not Path(".env").exists():
    ejemplo = Path(".env.example").read_text(encoding="utf-8")
    clave = secrets.token_urlsafe(64)
    with Path(".env").open("x", encoding="utf-8") as archivo:
        archivo.write(ejemplo.replace("SECRET_KEY=", "SECRET_KEY=" + clave, 1))
'@ | python -

if (-not (Test-Path -LiteralPath '.\local.sqlite3')) {
    Copy-Item -LiteralPath '.\desarrollo.sqlite3' -Destination '.\local.sqlite3'
}
```

Si ya tenías un archivo `.env`, revisa estos valores antes de migrar. Las variables del proceso tienen prioridad. Mantén la clave y la copia de trabajo fuera de Git.

| Variable | Configuración local |
| --- | --- |
| `SECRET_KEY` | Clave aleatoria propia de este entorno. Debe tener un valor. |
| `DEBUG` | `True` únicamente en desarrollo. |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1]` |
| `CSRF_TRUSTED_ORIGINS` | Vacía para la web local del mismo origen. |
| `SQLITE_PATH` | `local.sqlite3`, para conservar intacta la base de demostración. |
| `STATIC_ROOT` | `staticfiles`, destino de los archivos recopilados por `collectstatic`. |
| `MEDIA_ROOT` | `media`, que contiene las portadas en `juegos/`. |
| `DEMO_PASSWORD` | Vacía al usar la base incluida. Solo se necesita para crear cuentas de prueba o cambiar sus claves. |

### 3. Aplicar las migraciones e iniciar la tienda

```powershell
python manage.py check
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Abre el [catálogo local](http://127.0.0.1:8000/) y elige un juego disponible con stock. Inicia sesión, indica el teléfono y la cantidad y confirma la compra. El código y el total del comprobante deben coincidir con los de [Mis pedidos](http://127.0.0.1:8000/mis-pedidos/). Detén el servidor con `Ctrl+C`.

## Cuentas de evaluación y permisos

La copia incluida contiene cinco categorías, quince juegos y cuatro compras sintéticas. Hay catorce juegos visibles, uno de ellos agotado. Las migraciones crean las tablas. El catálogo y las portadas proceden de `desarrollo.sqlite3` y `media/juegos/`.

| Usuario | Rol | Acceso |
| --- | --- | --- |
| `cliente1` | Cliente | Puede comprar y consultar sus dos pedidos iniciales y los que cree después. |
| `cliente2` | Cliente | Tiene su propio historial de dos compras. Sirve para comprobar el aislamiento entre cuentas. |
| `bodega` | Personal del grupo Bodega | Puede consultar y modificar juegos, ver pedidos y corregir su teléfono en el panel. Puede actualizar precio, stock y disponibilidad por API. |
| `admin` | Superusuario | Administra usuarios, grupos y catálogo. Los pedidos se crean mediante la tienda o la API y su eliminación está bloqueada. |

**Son cuentas temporales con la contraseña de evaluación facilitada por el docente.** El docente debe poder usar `/admin/` por HTTPS con las cuentas de personal durante la evaluación. La clave compartida de `admin` da acceso privilegiado. Dedica el servidor a esta demostración, usa datos ficticios y retira las cuentas al finalizar la evaluación.

`python manage.py seed_demo` comprueba las identidades y los permisos y completa hasta dos compras por cliente activo. Repetirlo conserva los pedidos existentes, las claves y las cuentas desactivadas. Para desactivar las cuatro cuentas sin borrar sus compras, ejecuta `python manage.py seed_demo --deactivate`. La [guía de etapas](docs/ETAPAS.md) explica cómo reactivarlas y cambiar sus claves de forma explícita.

## Rutas del sitio

| Ruta | Acceso y función |
| --- | --- |
| `/` | Catálogo público. Admite `?q=mono&categoria=2`. |
| `/juego/<id>/` | Detalle público. La compra requiere sesión y se envía por POST. |
| `/registro/` y `/login/` | Registro e inicio de sesión. La cuenta nueva ingresa automáticamente. |
| `/logout/` | Cierre de sesión mediante POST con protección CSRF. |
| `/mis-pedidos/` | Historial de la cuenta, ordenado desde la compra más reciente. |
| `/comprobante/` | Último comprobante de la sesión. |
| `/comprobante/<id>/` | Comprobante del titular. Una compra ajena devuelve 404. |
| [`/admin/`](http://127.0.0.1:8000/admin/) | Panel para personal autorizado. Permite buscar pedidos por código o usuario y filtrarlos por juego y fecha. |

## Probar la API con Thunder Client

Con el servidor en ejecución, crea un entorno local y privado. Define `base` como `http://127.0.0.1:8000`, sin barra final. Usa `{{base}}` seguido de cada ruta, conserva la barra de cierre y selecciona **JSON** para los cuerpos de POST y PATCH. Envía `Content-Type: application/json` en esas solicitudes.

1. Para las consultas públicas elige **No Auth**. Define `juego=2` y `categoria=2` para usar Monopoly Clasico en la copia inicial. Si cambió el catálogo, elige un juego visible con al menos dos unidades y usa sus campos `id` y `categoria_id`.
2. Guarda la clave de evaluación en la variable privada `clave`. Solicita los tokens con el cuerpo de la tabla, primero como `cliente1` y luego como `cliente2` y `bodega`, cambiando solo `username`. Guarda cada `access` por separado en `access1`, `access2` y `accessBodega`. Conserva el `refresh` de `cliente1` en `refresh1`.
3. Para las solicitudes privadas usa la cabecera `Authorization: Bearer {{access1}}` o reemplaza la variable por la de la cuenta indicada. El acceso dura 30 minutos. La renovación dura 24 horas y se envía en el cuerpo sin cabecera de autorización. Sustituye `access1` por el nuevo token devuelto.
4. Crea una compra como `cliente1` y copia el `id` de la respuesta a `pedido`. Con los precios iniciales, dos unidades del juego 2 suman $40.000 CLP. Usa el mismo pedido en las pruebas de acceso entre cuentas. Envía los identificadores como números y deja los tokens y la clave fuera de capturas, archivos exportados y Git.

### Peticiones y respuestas esperadas

| Método | Ruta | Descripción | Token exigido | Quién | Ejemplo de petición | Respuesta principal |
| --- | --- | --- | --- | --- | --- | --- |
| GET | `/api/categorias/` | Listar categorías | No | Público | `{{base}}/api/categorias/` | 200 · Lista con ID y nombre |
| GET | `/api/categorias/<id>/` | Consultar una categoría | No | Público | `{{base}}/api/categorias/{{categoria}}/` | 200 · Categoría |
| GET | `/api/juegos/` | Listar juegos | No | Público | `{{base}}/api/juegos/` | 200 · Juegos visibles, incluidos los agotados |
| GET | `/api/juegos/<id>/` | Ver un juego | No | Público | `{{base}}/api/juegos/{{juego}}/` | 200 · Juego con imagen, precio y stock |
| GET | `/api/juegos/` | Filtrar por categoría | No | Público | `{{base}}/api/juegos/?categoria={{categoria}}` | 200 · Juegos de esa categoría |
| GET | `/api/juegos/` | Buscar por nombre | No | Público | `{{base}}/api/juegos/?buscar=mono` | 200 · Coincidencias |
| GET | `/api/juegos/` | Combinar filtros | No | Público | `{{base}}/api/juegos/?categoria={{categoria}}&buscar=mono` | 200 · Coincidencias en la categoría |
| POST | `/api/token/` | Iniciar acceso API | No | Cuenta activa | `{"username":"cliente1","password":"{{clave}}"}` | 200 · `access` y `refresh` |
| POST | `/api/token/refresh/` | Renovar acceso | `refresh` | Titular | `{"refresh":"{{refresh1}}"}` | 200 · Nuevo `access` |
| POST | `/api/pedidos/` | Comprar un juego | `access` | Cuenta activa | `{"juego":{{juego}},"telefono":"000000000","cantidad":2}` | 201 · ID, código, precio, total y datos de compra |
| GET | `/api/pedidos/` | Ver compras propias | `access` | Titular | `{{base}}/api/pedidos/` | 200 · Lista de pedidos propios |
| GET | `/api/pedidos/<id>/` | Consultar una compra | `access` | Titular | `{{base}}/api/pedidos/{{pedido}}/` | 200 · Pedido con precio histórico |
| PATCH | `/api/juegos/<id>/` | Actualizar stock | `access` | Personal | `{{base}}/api/juegos/{{juego}}/` con `{"stock":15}` | 200 · Juego actualizado |

Los listados son arreglos JSON sin paginación. El personal autenticado también puede leer los juegos ocultos. Los pedidos de la API siempre son propios, incluso para el administrador. Para consultar las ventas de otras cuentas con los permisos correspondientes, usa el panel web.

### Comprobar errores y permisos

Haz las pruebas en la copia de trabajo. El POST de compra descuenta unidades y el PATCH de stock fija la cantidad indicada.

| Solicitud | Autorización y datos | Resultado |
| --- | --- | --- |
| `POST {{base}}/api/pedidos/` | `access1` y el cuerpo de compra con `"cantidad":6` | 400 · Rechaza la cantidad y conserva el stock. |
| `GET {{base}}/api/pedidos/` | Sin cabecera de autorización, aunque exista sesión web | 401 · Exige JWT. |
| `PATCH {{base}}/api/juegos/{{juego}}/` | `access1` y `{"stock":15}` | 403 · El cliente carece de permiso. |
| `GET {{base}}/api/pedidos/{{pedido}}/` | `access2` para el pedido de `cliente1` | 404 · El pedido ajeno queda fuera del historial. |
| `DELETE {{base}}/api/juegos/{{juego}}/` | `accessBodega` | 405 · La API impide eliminar juegos. |

El PATCH admite exclusivamente `precio` y `stock` como enteros no negativos y `disponible` como booleano. Ninguna ruta admite DELETE. La [guía de la API](docs/API.md) detalla la validación y los conflictos de integridad.

## Pruebas

Ejecuta desde la misma carpeta y con el entorno virtual activo.

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
python -m pruebas.stock_concurrente
```

La última prueba usa una base SQLite temporal. En cada ronda dos clientes compiten por la última unidad. Se esperan una compra, un rechazo y cero unidades restantes. Se ejecutan diez rondas por combinación de web y API.

## Despliegue y limitaciones

La [guía de despliegue](docs/DESPLIEGUE.md) incluye la instalación en PythonAnywhere y la verificación de la URL. El servidor WSGI debe cargar `config.wsgi:application` desde la raíz del proyecto. El instalador genera una clave exclusiva, configura `DEBUG=False` y registra el dominio HTTPS. La base y las portadas quedan en una carpeta persistente.

Con el entorno del servidor activo, ejecuta `python manage.py migrate`, `python manage.py collectstatic --noinput`, `python manage.py comprobar_recursos` y `python manage.py check --deploy`. Vincula `/static/` a `STATIC_ROOT` y `/media/juegos/` a la subcarpeta `juegos/` de `MEDIA_ROOT`.

- La URL HTTPS, las rutas del proveedor y la persistencia tras un reinicio siguen pendientes de verificación.
- Los pedidos anteriores sin titular ni precio histórico quedan fuera de los historiales personales. La aplicación evita atribuirlos por coincidencia de correo.
- El historial original contiene una clave expuesta y datos de contacto antiguos. Rota la clave donde se haya utilizado y mantén la base histórica fuera de la demostración y del servidor público.

Consulta también la [declaración de uso de IA](USO_IA.md), las [comprobaciones por etapa](docs/ETAPAS.md), la [guía de defensa](docs/GUIA_DEFENSA.md) y la [matriz de la rúbrica](docs/CUMPLIMIENTO_RUBRICA.md).
