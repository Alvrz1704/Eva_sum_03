# Juegomania · Diez etapas del taller

La numeración empieza en 0 para incluir la auditoría inicial. Cada etapa agrupa tareas relacionadas de la especificación y conserva un commit por funcionalidad.

| Etapa | Alcance | Etapas originales |
| --- | --- | --- |
| 0 | Auditar el repositorio, las bases, las imágenes y los permisos de Bodega. | 0 |
| 1 | Registrar cuentas, validar el correo único, iniciar y cerrar sesión y adaptar el menú. | 1 y 2 |
| 2 | Asignar pedidos a cuentas, exigir sesión para comprar y compartir la validación y el descuento de stock. | 3 a 5 |
| 3 | Añadir Mis pedidos al menú, restringir los comprobantes a su propietario y actualizar el panel de Django. | 6 y 7 |
| 4 | Configurar DRF y exponer categorías y juegos públicos con búsqueda y filtros combinables. | 8 a 10 |
| 5 | Implementar JWT, pedidos privados, actualización de juegos por personal y restricciones de métodos HTTP. | 11 a 14 |
| 6 | Preparar las cuatro cuentas, los permisos y los pedidos de prueba. Revisar la configuración de seguridad. | 15 y 16 |
| 7 | Probar el flujo completo y preparar los estáticos y las imágenes para producción. | 17 y 18 |
| 8 | Preparar el despliegue y verificar el sitio publicado cuando haya acceso y autorización. | 19 |
| 9 | Completar el README, la declaración de IA, la guía de defensa, la auditoría final y la matriz de cumplimiento. | 20 y 21 |

## Cómo comprobar la etapa 1

Desde la carpeta que contiene `manage.py`, con el entorno de desarrollo configurado, ejecutar en PowerShell

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py runserver
```

1. Abrir el [catálogo local](http://127.0.0.1:8000/) y elegir un juego. Entrar en **Registrarse** desde esa página.
2. Crear una cuenta con un correo de prueba. El sitio inicia sesión de inmediato y vuelve al juego. Sin un destino de retorno válido, abre el catálogo.
3. Cerrar sesión. Intentar crear otra cuenta con un nombre de usuario diferente y el mismo correo en mayúsculas. El formulario debe indicar el conflicto debajo del correo.
4. Iniciar sesión desde el detalle de un juego con la primera cuenta. Al volver, el menú debe mostrar el nombre y la opción de salir. El enlace de administración solo aparece para el personal.

## Cómo comprobar la etapa 2

Desde la raíz de Git y con el entorno local configurado, ejecutar en PowerShell

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe -m pruebas.stock_concurrente
```

La última prueba prepara un archivo SQLite temporal y dos clientes independientes. En cada ronda se ofrece una unidad, se envían dos solicitudes al mismo tiempo y se comprueba que exista una sola venta y queden cero unidades. Desde la etapa 5 se ejecutan diez rondas por escenario, con dos sesiones web, con sesión web y JWT y con dos JWT.

1. Visitar un juego con unidades disponibles sin iniciar sesión. Elegir **Inicia sesión para pedir** y comprobar que se vuelve al juego después del ingreso.
2. Revisar el nombre de la cuenta. Introducir solo teléfono y cantidad. El límite es de cinco unidades por pedido, sujeto al stock disponible.
3. Confirmar y comprobar que se muestra el código de pedido y el total en CLP. Cambiar el precio del juego en el administrador con otra sesión y recargar el comprobante. El importe debe permanecer igual.
4. Salir y abrir `/comprobante/`. El sitio debe pedir el ingreso. Una segunda cuenta no debe ver el comprobante de la primera.

### Datos anteriores

La migración `0003_cuenta_y_precio_pedido` deja en `NULL` el usuario y el precio unitario de los pedidos previos. La base original carece de esa información. Atribuir compras por coincidencia de correo podría exponer datos ajenos. El importe histórico queda desconocido y esos pedidos permanecen fuera de las cuentas públicas.

Los pedidos nuevos guardan el titular, el nombre, el correo y el precio de compra. El total se calcula en el servidor a partir de ese precio. Antes de migrar un servidor, guardar una copia de su base. Revertir a `0002` descarta las columnas nuevas.

Consultar la [guía de despliegue](DESPLIEGUE.md) para revisar la estructura del repositorio y comprobar qué versión se publica.

## Cómo comprobar la etapa 3

Para probar el historial y el panel con cuentas y compras temporales, ejecutar

```powershell
.\.venv\Scripts\python.exe manage.py test Juegomania.test_historial Juegomania.test_admin
```

1. Iniciar sesión, crear dos pedidos y abrir **Mis pedidos**. El más reciente debe aparecer primero. Cada tarjeta muestra la portada, el código, la fecha y hora de Chile, la cantidad y el total de la compra en CLP.
2. Abrir el comprobante más antiguo y copiar su dirección. Al visitar `/comprobante/` se sigue viendo la última compra de esa sesión.
3. Cerrar sesión y abrir el enlace copiado. Debe aparecer el formulario de ingreso. Al entrar con otra cuenta el enlace debe responder con un error 404. Una cuenta sin compras verá una invitación a explorar el catálogo en `/mis-pedidos/`.
4. En `/admin/`, con los permisos correspondientes, buscar por usuario o código. Filtrar por fecha o juego y comprobar que el total use el precio guardado en el pedido.

### Permisos del panel

La prueba reproduce los permisos originales de Bodega en una base temporal. La preparación persistente de los usuarios y el grupo de demostración corresponde a la etapa 6.

| Operación | Permiso original de Bodega | Alcance |
| --- | --- | --- |
| Consultar y cambiar juegos | `view_juego`, `change_juego` | Incluye imagen, precio, disponibilidad y stock. |
| Consultar y cambiar pedidos | `view_pedido`, `change_pedido` | Permite consultar el listado general y corregir el teléfono. |

El panel mantiene el titular, los datos de compra y las cantidades en modo de lectura. Las altas manuales omitirían el descuento de existencias y el borrado eliminaría el comprobante sin reponer stock. Por eso se bloquean ambas operaciones sobre pedidos, incluso para superusuarios. En la tienda, tanto el personal como los clientes ven exclusivamente sus propios pedidos.

## Etapas 4 y 5 · Catálogo y pedidos por API

La [guía de la API](API.md) describe los campos, los métodos, los permisos y los estados HTTP. Para repetir las pruebas de este bloque desde la raíz de Git

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py test Juegomania.test_api_publica Juegomania.test_jwt Juegomania.test_api_pedidos Juegomania.test_api_crear_pedido Juegomania.test_api_staff Juegomania.test_api_metodos
.\.venv\Scripts\python.exe -m pruebas.stock_concurrente
```

El segundo cliente que intenta comprar la última unidad por la API puede recibir un 400 por juego agotado. La prueba comprueba ese mensaje, la cantidad de pedidos y el stock final de cada ronda.

## Etapa 6 · Cuentas y pedidos de demostración

La base `desarrollo.sqlite3` de esta etapa incluye cinco categorías, quince juegos con sus portadas, cuatro cuentas de evaluación y cuatro compras sintéticas. Hay catorce juegos visibles, uno de ellos agotado. El juego restante está oculto. Los cuatro pedidos descuentan una unidad cada uno mediante el servicio normal de compra.

| Cuenta | Personal | Superusuario | Grupo | Pedidos iniciales |
| --- | --- | --- | --- | --- |
| admin | Sí | Sí | Ninguno | 0 |
| bodega | Sí | No | Bodega | 0 |
| cliente1 | No | No | Ninguno | 2 |
| cliente2 | No | No | Ninguno | 2 |

Las cuatro cuentas utilizan la contraseña de evaluación de la pauta. La base contiene los valores codificados por Django. El administrador de prueba tiene privilegios completos y su clave es compartida. Reservar estas cuentas para una evaluación aislada. Antes de exponerlas en internet, confirmar con el docente las condiciones de acceso al panel.

### Repetir la preparación local

En una copia nueva del repositorio, configurar el archivo privado `.env` a partir de `.env.example` con una clave local aleatoria y `SQLITE_PATH=local.sqlite3`. El catálogo y sus imágenes se distribuyen con el proyecto. Las migraciones por sí solas crean tablas vacías.

```powershell
if (-not (Test-Path -LiteralPath '.\local.sqlite3')) {
    Copy-Item -LiteralPath '.\desarrollo.sqlite3' -Destination '.\local.sqlite3'
}
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py test Juegomania.test_seed_demo
```

El comando completa los pedidos que faltan hasta llegar a dos por cliente activo. Para crear cuentas en una base de catálogo sin usuarios, definir temporalmente `DEMO_PASSWORD` con la contraseña de la pauta en el entorno privado y retirarla después. El comando comprueba la identidad y los permisos de las cuentas existentes. Si detecta un conflicto o faltan unidades con imagen, revierte la operación.

- `python manage.py seed_demo` conserva las contraseñas, los pedidos previos y las cuentas desactivadas.
- `python manage.py seed_demo --deactivate` desactiva las cuatro cuentas sin borrar pedidos.
- `python manage.py seed_demo --reset-password` cambia expresamente las claves a la indicada mediante `DEMO_PASSWORD` y reactiva las cuentas.

La [revisión de seguridad](DESPLIEGUE.md) incluye las variables del servidor y los dos avisos HSTS que dependen del dominio.
