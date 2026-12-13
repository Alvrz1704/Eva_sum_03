# Juego Manía · Cómo subir la etapa 3

El objetivo es que la rama `main` de [Alvrz1704/Eva_sum_03](https://github.com/Alvrz1704/Eva_sum_03) tenga un único `manage.py` en la raíz, con el registro, el inicio de sesión, los pedidos asociados a cuentas, el historial, los comprobantes individuales y el panel actualizado. El último commit de esta entrega es `981a005`.

Este paquete reúne los cambios hasta la etapa 3 e incluye la última subida de la etapa 1 en su historial. El paquete de la etapa 2 quedó desactualizado para esta rama. Usar solo el de la etapa 3.

Antes de publicar, confirmar que quien usa Git tiene permiso de escritura. Si un servicio despliega automáticamente desde GitHub, verificar su directorio de trabajo, la copia de respaldo de su base y las variables del servidor. La tienda necesita una clave propia. Las versiones antiguas del repositorio conservan una clave expuesta y datos de contacto.

## Si trabajas en el equipo de desarrollo

La rama local ya está preparada. Abrir PowerShell y revisar la ruta y el origen.

```powershell
Set-Location -LiteralPath 'C:\Users\siste\workspaces\Eva_sum_03-main\Eva_sum_03-main'
git status -sb
git remote get-url origin
git ls-tree -r --name-only main | Select-String '(^|/)manage\.py$'
```

Si el destino es el repositorio indicado y la búsqueda devuelve solo `manage.py`, la persona autorizada puede ejecutar `git push origin main`. Git conserva los commits individuales.

## Si la persona con permisos usa otro equipo

Entregarle el archivo `Juegomania-etapa-3.bundle` junto con esta guía. Es un paquete incremental para Git basado en `66599fa`. Evitar la opción de subir archivos desde el navegador, que puede generar otra copia anidada.

Desde una carpeta que contenga el paquete, usar PowerShell y Git. Estos comandos preparan una copia independiente en una carpeta nueva sin abrir los archivos de la versión vieja.

```powershell
$paquete = (Resolve-Path -LiteralPath '.\Juegomania-etapa-3.bundle' -ErrorAction Stop).Path
$destino = 'revision-juegomania.git'
if (Test-Path -LiteralPath $destino) { throw 'Usa una carpeta nueva para la revisión.' }
git clone --bare --single-branch --branch main https://github.com/Alvrz1704/Eva_sum_03.git $destino
if ($LASTEXITCODE -ne 0) { throw 'No se pudo obtener el repositorio.' }
git -C $destino bundle verify $paquete
if ($LASTEXITCODE -ne 0) { throw 'El paquete no corresponde a este historial.' }
git -C $destino fetch --no-tags $paquete refs/heads/main:refs/heads/main
if ($LASTEXITCODE -ne 0) { throw 'Revisar los cambios en GitHub antes de continuar.' }
git -C $destino log -1 --oneline main
git -C $destino ls-tree -r --name-only main | Select-String '(^|/)manage\.py$'
```

Tras comprobar que la revisión indica `981a005` y un único `manage.py`, quien tenga permiso puede ejecutar `git -C $destino push origin main`. Si hay cambios nuevos en GitHub, detenerse y revisarlos sin forzar el envío.

## Cómo verificar el resultado

1. En GitHub, comprobar que `main` muestra el commit `981a005`, sin una segunda carpeta de proyecto. Si el programa automatizado revisa GitHub, volver a ejecutarlo tras el envío.
2. Si existe un servicio de hosting, comprobar en su panel que use la rama y el commit correctos, la raíz del repositorio y el módulo `config.wsgi:application`.
3. Al disponer de una URL pública HTTPS, abrirla en una ventana privada y revisar el catálogo, el registro, el acceso y el botón **Inicia sesión para pedir** de un juego con stock. Revisar también que la ruta /mis-pedidos/ pida iniciar sesión y que al ingresar muestre solo las compras propias.
