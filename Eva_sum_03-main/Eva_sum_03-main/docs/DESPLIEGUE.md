# Juego Manía · Comprobación del directorio de despliegue

## Versión que debe arrancar

El directorio de ejecución es la raíz de Git, donde conviven `manage.py`, `requirements.txt`, `config/wsgi.py` y `Juegomania/`. El módulo de aplicación es `config.wsgi:application`. En un panel de hosting que solicite una carpeta relativa al repositorio, usar la raíz según la sintaxis del proveedor. El nombre de la carpeta que contiene un ZIP descargado no forma parte de esa ruta.

El 12 de diciembre de 2026, el commit remoto `71169e8` contenía un proyecto en la raíz y otro en `Eva_sum_03-main/Eva_sum_03-main/`. Ambos eran anteriores a las pantallas de cuentas. La integración local conserva el historial de ambas ramas y reúne el código vigente en la raíz.

La subida posterior `66599fa` incorporó el registro y el ingreso únicamente a la copia anidada. Los 23 archivos se cotejaron con la etapa 1. El código, el catálogo y las capturas ya existían. La base local incluida solo difería en las fechas de aplicación de las migraciones. La integración conserva esa subida en el historial, con la aplicación vigente en la raíz y las capturas y la base privada fuera del árbol de trabajo compartido. El paquete incremental de la etapa 2 es anterior a esa subida. Usar la rama integrada más reciente.

En `34ea9c9` se subió la etapa 2 dentro de la misma carpeta, con el paquete Git, una guía y capturas de prueba. Los 25 archivos corresponden al trabajo de la etapa 2 ya integrado. La rama local incorpora ese commit y conserva una sola aplicación en la raíz. Subir el propio archivo `.bundle` desde la web de GitHub solo lo añade como archivo. Para aplicar sus commits se usa `git fetch` en una copia del repositorio.

El commit `517b7eb` añadió los 22 archivos de la etapa 3, incluidos un segundo paquete y las capturas. Se verificó su correspondencia con la versión integrada `981a005`. La raíz de ese commit remoto todavía contenía la tienda original. La integración posterior conserva las dos historias y aplica en la raíz las etapas 4 a 6.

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
| `MEDIA_ROOT` | Directorio persistente que contiene `juegos/` y las nuevas imágenes. |
| `DEMO_PASSWORD` | Solo durante el alta o la rotación explícita de cuentas de evaluación, en un entorno aislado. |

En producción Django redirige a HTTPS, exige cookies seguras para sesión y CSRF y configura HSTS por una hora. Se conserva el middleware CSRF. El encabezado de proxy queda pendiente de conocer el proveedor. Al activar la aplicación hay que comprobar que Django reconozca HTTPS y que las imágenes de la API tengan el esquema correcto.

Se ejecutó `python manage.py check --deploy` con dos configuraciones. En desarrollo HTTP aparecieron los avisos W004, W008, W012, W016 y W018, correspondientes a HSTS, redirección, cookies y depuración. En la simulación con `DEBUG=False`, una clave efímera, un dominio de ejemplo y rutas temporales quedaron dos avisos.

- **security.W005** se mantiene hasta confirmar que todos los subdominios admiten HTTPS.
- **security.W021** se mantiene porque el responsable del dominio aún debe decidir si solicita la precarga de HSTS.

Repetir la revisión con el dominio y almacenamiento reales. El registro de un superusuario de evaluación con la clave compartida del curso puede dar control del panel a terceros. Antes de exponerlo a internet hay que acordar con el responsable y el docente las condiciones de acceso para la evaluación.
