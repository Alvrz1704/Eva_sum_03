# Juego Manía · Comprobación del directorio de despliegue

## Versión que debe arrancar

El directorio de ejecución es la raíz de Git, donde conviven `manage.py`, `requirements.txt`, `config/wsgi.py` y `Juegomania/`. El módulo de aplicación es `config.wsgi:application`. En un panel de hosting que solicite una carpeta relativa al repositorio, usar la raíz según la sintaxis del proveedor. El nombre de la carpeta que contiene un ZIP descargado no forma parte de esa ruta.

El 12 de diciembre de 2026, el commit remoto `71169e8` contenía un proyecto en la raíz y otro en `Eva_sum_03-main/Eva_sum_03-main/`. Ambos eran anteriores a las pantallas de cuentas. La integración local conserva el historial de ambas ramas y reúne el código vigente en la raíz.

La subida posterior `66599fa` incorporó el registro y el ingreso únicamente a la copia anidada. Los 23 archivos se cotejaron con la etapa 1. El código, el catálogo y las capturas ya existían. La base local incluida solo difería en las fechas de aplicación de las migraciones. La integración conserva esa subida en el historial, con la aplicación vigente en la raíz y las capturas y la base privada fuera del árbol de trabajo compartido. El paquete incremental de la etapa 2 es anterior a esa subida. Usar la rama integrada más reciente.

En `34ea9c9` se subió la etapa 2 dentro de la misma carpeta, con el paquete Git, una guía y capturas de prueba. Los 25 archivos corresponden al trabajo de la etapa 2 ya integrado. La rama local incorpora ese commit y conserva una sola aplicación en la raíz. Subir el propio archivo `.bundle` desde la web de GitHub solo lo añade como archivo. Para aplicar sus commits se usa `git fetch` en una copia del repositorio.

El commit `517b7eb` añadió los 22 archivos de la etapa 3, incluidos un segundo paquete y las capturas. Se verificó su correspondencia con la versión integrada `981a005`. La raíz de ese commit remoto todavía contenía la tienda original. La integración posterior conserva las dos historias y aplica en la raíz las etapas 4 a 6.

La siguiente carga, `4de490d`, volvió a modificar únicamente la carpeta anidada. Se compararon sus 26 archivos con la etapa 6 integrada en `77a2850` y la copia privada local. Coincidían al normalizar los saltos de línea de los textos. La integración conserva el commit remoto y publica en el árbol local solo el proyecto de la raíz, con la base sintética y sin `local.sqlite3`.

## Cómo actualizar la rama del taller

Usar Git desde la carpeta que contiene `.git` y `manage.py`. Subir una carpeta descomprimida con el botón de carga de archivos puede crear otra copia del proyecto. En el equipo de trabajo, verificar la rama y la estructura antes de publicar.

```powershell
git rev-parse --show-toplevel
git remote get-url origin
git fetch origin main
git ls-tree -r --name-only main | Select-String '(^|/)manage\.py$'
git log --oneline origin/main..main
git merge-base --is-ancestor origin/main main
if ($LASTEXITCODE -ne 0) { throw 'Revisar los cambios nuevos de GitHub antes de publicar.' }
```

El destino debe ser [Alvrz1704/Eva_sum_03](https://github.com/Alvrz1704/Eva_sum_03) y el único resultado de la búsqueda debe ser `manage.py`. El historial anterior ya publicado incluye una clave y datos de contacto. Antes de actualizar un servicio conectado, sustituir la clave expuesta donde se haya utilizado, asegurar la base del servidor y revisar su directorio de trabajo. La integración conserva el historial anterior.

Con autorización y una cuenta con escritura, el comando para subir los commits de la rama local es `git push origin main`. Si Git rechaza el envío por cambios en el servidor, integrar esos cambios y repetir las pruebas. Después del envío, verificar en GitHub el identificador de `main` y la presencia de un solo proyecto en la raíz.

## Comprobaciones antes de publicar

1. En el panel del servicio, confirmar el repositorio, la rama, el directorio de trabajo y el identificador del commit desplegado. Si conserva la ruta anidada, corregirla al seleccionar la nueva versión.
2. Desde la raíz de Git, verificar la estructura con `python manage.py test config.test_estructura`. La comprobación falla si el árbol contiene más de un `manage.py`.
3. Configurar una clave de servidor nueva, hosts y orígenes HTTPS concretos y almacenamiento persistente. Mantener separadas las bases local, de desarrollo y de producción. No sustituir la base del servidor por una copia del repositorio.
4. Tras desplegar, abrir la portada pública en una sesión privada. Comprobar los enlaces de registro e ingreso, las rutas `/registro/` y `/login/`, y el detalle de un juego con stock. Verificar la imagen y el enlace para iniciar sesión antes de comprar.

## Estado de la comprobación externa

Al revisar GitHub no se encontró una URL de la aplicación, un despliegue registrado ni un archivo que identificara el servicio. El directorio activo del proveedor y la versión servida por HTTPS siguen pendientes de verificación. Una prueba local no acredita la publicación.

## Configuración de servidor y revisión de seguridad

En el servidor, definir las variables mediante el panel del proveedor. Generar una `SECRET_KEY` aleatoria nueva de al menos 50 caracteres y mantenerla privada. Usar `DEBUG=False`. La clave de la versión original se considera expuesta. Ni esa clave ni la del equipo de desarrollo deben reutilizarse en el servidor.

| Variable | Valor que se debe configurar |
| --- | --- |
| `ALLOWED_HOSTS` | Dominio publicado, `localhost` y `127.0.0.1`, separados por comas y sin comodines. |
| `CSRF_TRUSTED_ORIGINS` | Origen HTTPS real con su esquema y sin ruta. Añadir otros solo si se necesitan. |
| `SQLITE_PATH` | Archivo persistente exclusivo del servidor, fuera del directorio que se sustituye al desplegar. |
| `STATIC_ROOT` | Carpeta de destino de `collectstatic`. Por defecto es `staticfiles` dentro del proyecto. |
| `MEDIA_ROOT` | Directorio persistente que contiene `juegos/` y las nuevas imágenes. |
| `DEMO_PASSWORD` | Solo durante el alta o la rotación explícita de cuentas de evaluación, en un entorno aislado. |

En producción Django redirige a HTTPS, exige cookies seguras para sesión y CSRF y configura HSTS por una hora. Se conserva el middleware CSRF. El encabezado de proxy queda pendiente de conocer el proveedor. Al activar la aplicación hay que comprobar que Django reconozca HTTPS y que las imágenes de la API tengan el esquema correcto.

Se ejecutó `python manage.py check --deploy` con dos configuraciones. En desarrollo HTTP aparecieron los avisos W004, W008, W012, W016 y W018, correspondientes a HSTS, redirección, cookies y depuración. En la simulación con `DEBUG=False`, una clave efímera, un dominio de ejemplo y rutas temporales quedaron dos avisos.

- **security.W005** se mantiene hasta confirmar que todos los subdominios admiten HTTPS.
- **security.W021** se mantiene porque el responsable del dominio aún debe decidir si solicita la precarga de HSTS.

Repetir la revisión con el dominio y el almacenamiento reales. El docente necesita entrar a `/admin/` desde Internet con las cuentas de la pauta. Conservar el formulario de Django y sus permisos. `admin` tiene control completo y `bodega` tiene acceso limitado. `cliente1` y `cliente2` acceden por `/login/`. Cualquier persona con la clave compartida de `admin` podría modificar el sitio. Dedicar la instancia a la evaluación y utilizar datos ficticios. Al terminar la revisión y publicarse las notas, retirar la instancia o ejecutar `python manage.py seed_demo --deactivate`, revisar si se crearon otras cuentas con privilegios y renovar la clave del servidor antes de reutilizarlo.

## Primera instalación en PythonAnywhere

Esta es la opción preparada para la evaluación. El [plan gratuito](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) admite una aplicación con un proceso web, dos consolas y 512 MiB de disco. La aplicación caduca al mes. Revisar la fecha de vencimiento y renovarla con anticipación hasta la publicación de las notas. El [subdominio admite HTTPS](https://www.pythonanywhere.com/pricing/) y las conexiones salientes del plan tienen restricciones.

Se eligió este servicio porque permite conservar el archivo [SQLite](https://help.pythonanywhere.com/pages/KindsOfDatabases/) y las portadas en el [directorio de la cuenta](https://help.pythonanywhere.com/pages/FileBrowser), separados del código que se reemplaza. El almacenamiento en red limita el rendimiento de SQLite. Usar un solo proceso y revisar la base elegida si crece la carga. [El servicio web gratuito de Render](https://render.com/docs/free) pierde los cambios locales al reiniciar o suspenderse, lo que exigiría almacenamiento adicional para esta aplicación.

### 1. Preparar el archivo y el dominio

Usar el ZIP de servidor de la entrega o generarlo en el equipo desde el commit integrado y revisado. Este comando solo incluye archivos versionados en el commit. Guardar el identificador para contrastarlo con el publicado.

```powershell
git rev-parse HEAD
git archive --format=zip --output=../JuegoMania-servidor.zip HEAD
```

En **Web → Add a new web app** elegir **Manual configuration** con Python 3.13. Copiar el dominio exacto indicado en **Web**. Si la versión de Python falta, revisar la [imagen del sistema](https://help.pythonanywhere.com/pages/ChangingSystemImage/) antes de crear el entorno. En **Files** subir `JuegoMania-servidor.zip` al directorio personal de la cuenta. El ZIP debe contener `manage.py` en su primer nivel.

### 2. Instalar en una consola Bash del alojamiento

Para una cuenta de evaluación nueva, ejecutar los bloques en orden. Si un comando falla, revisar el mensaje antes de continuar. La [configuración de Django](https://help.pythonanywhere.com/pages/DeployExistingDjangoProject/) usa el servidor WSGI del proveedor.

```bash
set -e
cd "$HOME"
umask 077
mkdir juegomania
unzip -q JuegoMania-servidor.zip -d juegomania
cd juegomania
test -f manage.py && test -f config/wsgi.py
python3.13 -m venv "$HOME/.venvs/juegomania"
source "$HOME/.venvs/juegomania/bin/activate"
python -m pip install --no-cache-dir -r requirements.txt
python -m pip check
read -rp 'Dominio de Web sin protocolo ni rutas ' DOMINIO
python despliegue/preparar.py "$DOMINIO"
python manage.py migrate --noinput
python manage.py seed_demo
python manage.py collectstatic --noinput
python manage.py comprobar_recursos
python manage.py check --deploy
du -sh "$HOME"
```

[El instalador](../despliegue/preparar.py) comprueba la base de demostración, copia las quince portadas vinculadas y guarda `tienda.sqlite3` y `media/juegos/` en `~/datos-juegomania/`. Genera un [archivo privado de entorno](https://help.pythonanywhere.com/pages/EnvironmentVariables/) en `~/juegomania/.env` con una clave nueva, el dominio y `DEBUG=False`. Si el archivo o el directorio de datos ya existen, se detiene. La base inicial incluye las cuatro cuentas de la pauta y cuatro pedidos. Dejar `DEMO_PASSWORD` sin definir.

### 3. Conectar la aplicación y los archivos

Sustituir `USUARIO` por el nombre de la cuenta del alojamiento. En **Web**, completar la configuración y guardar cada campo.

| Campo | Valor |
| --- | --- |
| Source code y Working directory | `/home/USUARIO/juegomania` |
| Virtualenv | `/home/USUARIO/.venvs/juegomania` |
| WSGI configuration file | Abrir el enlace del panel y sustituir su plantilla por el contenido de [pythonanywhere_wsgi.py](../despliegue/pythonanywhere_wsgi.py). |
| Static files · `/static/` | `/home/USUARIO/juegomania/staticfiles/` |
| Static files · `/media/juegos/` | `/home/USUARIO/datos-juegomania/media/juegos/` |

Los [estáticos recolectados](https://help.pythonanywhere.com/pages/DjangoStaticFiles/) y las [portadas subidas](https://help.pythonanywhere.com/pages/StaticFiles/) se sirven por esas dos rutas. Nunca vincular el directorio del proyecto, el directorio personal o la carpeta que contiene SQLite. Comprobar el certificado, activar [Force HTTPS](https://help.pythonanywhere.com/pages/ForcingHTTPS/) y pulsar **Reload**. Si hay errores, consultar **Error log**. Ante redirecciones repetidas, verificar cómo informa el proveedor del esquema HTTPS a Django antes de confiar en cabeceras del proxy.

### 4. Comprobar el sitio desde otra red

Desde el equipo local, con Python y la aplicación publicada, introducir el origen real con `https://`.

```powershell
$origen = Read-Host 'URL HTTPS de la tienda'
python despliegue/verificar_publicacion.py $origen
```

El [verificador](../despliegue/verificar_publicacion.py) solo lee páginas, estilos, imágenes y JSON. Comprueba también la protección de rutas sin sesión o token. Un resultado correcto no acredita que se pueda comprar o que se conserven los archivos al reiniciar. Completar los controles siguientes en la instancia de evaluación. Anotar fecha, dominio, commit, resultado y fallos, sin guardar credenciales.

| Controles de la pauta | Comprobación pendiente en Internet |
| --- | --- |
| 1 a 4 | Abrir el catálogo por HTTPS en una ventana privada, revisar portadas y entrar al detalle. |
| 5 a 7 | Registrar una cuenta ficticia, salir y volver a entrar desde un juego. |
| 8 a 10 | Comprar, abrir Mis pedidos, revisar el monto y probar el enlace del comprobante con otra cuenta. Debe responder 404. |
| 11 a 13 | Entrar a `/admin/` con las dos cuentas de personal, revisar los estilos, los cuatro usuarios, el grupo Bodega y sus permisos. Comprobar al menos dos pedidos por cliente. |
| 14 a 16 | Repetir los [ejemplos de la API](../README.md) en el dominio público. Revisar el catálogo anónimo, el 401 de pedidos sin JWT y la renovación de acceso. |
| 17 a 19 | Registrar el stock original, probar PATCH como cliente y como personal, restaurar el valor y comprobar que un juego oculto no aparece en la web ni la API pública. |
| 20 y 21 | Confirmar `DEBUG=False` en el servidor, probar un 404 sin datos técnicos y enviar formularios de registro, compra y administración sin errores CSRF. |
| 22 | Subir una portada de prueba desde el panel. Pulsar **Reload** y volver a comprobar el pedido, el stock y la imagen desde otra sesión. Registrar el tipo de reinicio que fue posible probar. |

Solo después de la comprobación, incluir el enlace real en el [README](../README.md) y actualizar la [matriz de cumplimiento](CUMPLIMIENTO_RUBRICA.md).

### Actualizaciones posteriores

Reservar un intervalo sin compras. Guardar fuera de las rutas públicas una copia privada de `.env`, del código actual y de `~/datos-juegomania/` con la base consistente y las portadas. Verificar el espacio disponible. Extraer el nuevo ZIP en otro directorio vacío, comprobar su raíz y transferir al código nuevo el archivo privado de entorno con permisos `0600`. Mantener la ruta final `~/juegomania`. Preservar `~/datos-juegomania/` tal como está. El instalador inicial se ejecuta una sola vez.

```bash
cd "$HOME/juegomania"
source "$HOME/.venvs/juegomania/bin/activate"
python -m pip install --no-cache-dir -r requirements.txt
python -m pip check
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py comprobar_recursos
python manage.py check --deploy
```

Si falta una portada, recuperar el archivo referenciado desde el respaldo antes de continuar. Pulsar **Reload** y repetir las comprobaciones. Ante una migración incompatible, restaurar conjuntamente la versión anterior y su respaldo de datos antes de reabrir la tienda.
