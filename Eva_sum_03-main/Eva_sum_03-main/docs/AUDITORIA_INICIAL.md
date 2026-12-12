# Juegomania · Auditoría del Taller Final TI3041

**Etapa 0 · 12 de diciembre de 2026 · Sección D-FB50-N4-P13-C2**

El taller continúa la [Sumativa 3 de Alvrz1704](https://github.com/Alvrz1704/Eva_sum_03) en el mismo proyecto Django. La revisión cubre el estado de `taller-juegos` en `27e0802`, antes de añadir el registro de cuentas.

## Base de trabajo

- La rama `main` conserva los 11 commits originales hasta `fcca847`. La rama de trabajo desciende de esa versión. Se conservaron las fechas y autorías.
- Las seis correcciones de la tienda ya están en el historial. Incluyen configuración por entorno (`1c19fe7`), catálogo de desarrollo (`5f99f63`), filtros HTML (`a5027a9`), formulario (`b7bc4fd`), transacción de stock (`e8d8614`) y código del comprobante (`27e0802`).
- El material de la otra evaluación se separó de la entrega. La rama anterior conserva sus documentos originales y la edición local del estudiante se respaldó fuera del árbol de Git.
- Al auditar no había remotos configurados. No se realizó ninguna publicación. El historial local del taller comienza el 12 de diciembre. No acredita un primer envío el 30 de noviembre.

**Precaución al publicar.** El historial de la Sumativa 3 contiene una clave expuesta y versiones antiguas de la base con datos de contacto. La clave debe rotarse donde se haya usado. Retirarla de la versión actual no borra las anteriores. Evitar transferir ese historial a otro destino público. Si el repositorio autorizado de la Sumativa 3 ya contiene esa historia y está configurado como `origin`, el comando para enviar la rama del taller es `git push -u origin taller-juegos`.

## Aplicación comprobada

| Área | Estado al inicio |
| --- | --- |
| Django | `manage.py`, proyecto `config`, aplicación `Juegomania`, idioma `es-cl` y zona `America/Santiago`. |
| Datos | `Categoria`, `Juego`, `Pedido` y `0001_initial` coinciden con la Sumativa 3. Cada pedido corresponde a un juego. Aún no tiene relación con una cuenta ni precio histórico. |
| Catálogo | `/` permite combinar `q` y `categoria`. Muestra 14 juegos disponibles, incluido uno agotado. El juego oculto devuelve 404 en `/juego/<id>/`. |
| Compra | `PedidoForm` solicita nombre, correo, teléfono y cantidad. `crear_pedido` comprueba el límite de 1 a 5 y actualiza el stock con una condición y una expresión `F` dentro de `transaction.atomic`. Todavía se puede comprar sin sesión. |
| Comprobante | `/comprobante/` usa el último pedido de la sesión. Muestra el código y formatea el total en CLP con el precio vigente. Faltan la comprobación de propiedad y el historial por cuenta. |
| Interfaz y panel | Cuatro plantillas HTML con Bootstrap y Font Awesome. Los tres modelos están registrados en `/admin/`. Django sirve los archivos de `media/juegos/` en desarrollo. La entrega de imágenes con HTTPS queda pendiente. |
| Acceso y API | El sitio aún no ofrece registro, inicio de sesión de clientes ni rutas REST. La prueba de bibliotecas se realizó fuera de la configuración de la aplicación. |

## Bases SQLite

Se consultaron las tres bases en modo de solo lectura. Los registros de categorías y juegos coinciden, incluidos precios, stock, disponibilidad e imágenes. Las tres superaron las comprobaciones de integridad y de claves foráneas.

| Archivo | Uso | Categorías | Juegos | Usuarios | Pedidos |
| --- | --- | ---: | ---: | ---: | ---: |
| `db.sqlite3` | Original local reservado, fuera del índice actual | 5 | 15 | 2 | 5 |
| `desarrollo.sqlite3` | Base de desarrollo incluida en Git | 5 | 15 | 0 | 0 |
| `local.sqlite3` | Copia de trabajo seleccionada por `SQLITE_PATH` en este equipo | 5 | 15 | 0 | 0 |

La base compartida se creó con migraciones y una copia exclusiva del catálogo. No contiene usuarios, sesiones, registros administrativos ni datos de compradores. Para trabajar en otra máquina, copiar `desarrollo.sqlite3` a `local.sqlite3` si esta última no existe y definir `SQLITE_PATH=local.sqlite3` en el archivo local `.env`. Así los pedidos y registros de uso diario quedan fuera de Git.

Los cinco pedidos originales contienen datos de contacto. Ningún correo de esos pedidos coincide con los de las cuentas existentes tras normalizarlos. No se deben asignar automáticamente a clientes de demostración. La base original permanece intacta.

## Cuentas y permisos

| Cuenta exigida | Personal | Superusuario | Grupo | Situación al inicio |
| --- | --- | --- | --- | --- |
| `admin` | Sí | Sí | Ninguno | Solo en la base original |
| `bodega` | Sí | No | Bodega | Solo en la base original |
| `cliente1` | No | No | Ninguno | Pendiente, requiere al menos dos pedidos propios |
| `cliente2` | No | No | Ninguno | Pendiente, requiere al menos dos pedidos propios |

El grupo `Bodega` original tiene los permisos `view_juego`, `change_juego`, `view_pedido` y `change_pedido`. No tiene permisos de alta ni de eliminación. La cuenta `bodega` no tiene permisos directos. No se comprobaron ni cambiaron contraseñas. La creación de las cuatro cuentas sintéticas corresponde a la etapa 15. La credencial compartida de evaluación supone un riesgo si se publica un superusuario accesible desde internet.

El modelo estándar de Django no exige correo único. Antes de habilitar el registro habrá que verificar el correo sin distinguir mayúsculas y resolver cómo impedir duplicados en registros simultáneos.

## Evidencia de verificación

| Comprobación | Resultado |
| --- | --- |
| Entorno | Python 3.13.7, Django 5.2.20 y Pillow 13.0.0 en el entorno del proyecto. `pip check` sin conflictos. |
| Migraciones | 19 aplicadas. `migrate --plan` sin operaciones y `makemigrations --check --dry-run` sin cambios. |
| Django | `manage.py check` sin incidencias. `manage.py test` ejecutó 15 pruebas sin fallos. |
| Navegación local | Catálogo público, 14 detalles visibles, 1 detalle oculto con 404, redirección al abrir un comprobante sin pedido y acceso a la pantalla de administración verificados con el cliente de Django. |
| Portadas | Las 16 imágenes versionadas se pudieron abrir y coinciden con el original. Las 15 rutas usadas por los juegos respondieron 200 en desarrollo. |
| Compatibilidad | En un entorno aislado con los mismos requisitos, DRF 3.18.3, SimpleJWT 5.5.1 y PyJWT 2.15.1 superaron `pip check`. Se creó un usuario temporal en memoria y se validó su token mediante la cabecera de autorización. Esto no verifica endpoints del proyecto. |

Los resultados pertenecen a la etapa inicial. El despliegue público, el resto de las funcionalidades y la revisión presencial siguen pendientes.
