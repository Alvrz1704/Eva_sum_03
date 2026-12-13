Utilice la ia para realizar los templates, especificamente como para las plantillas, tambien me apoye con el tema de las vistas (html y bootstrap), para que se vean bien reflejadas.
Al igual que para la solucion de errores, ya que me estanque en algunos puntos, como por ejemplo: al momento de dejar un juego como no disponible, que este no se muestre en la pagina inicial( me seguia apareciendo)
Tambien me apoye para la creacion de models en los models.

## Taller final TI3041 — Juegomania

### 12 de diciembre de 2026 · Preparación y auditoría

Se utilizó ChatGPT para preparar las indicaciones del taller. La primera interpretación de la pauta correspondía a otra evaluación. Tras revisar el documento oficial se mantuvieron la tienda de juegos, sus plantillas Django, el panel y el máximo de cinco unidades.

OpenAI Codex inspeccionó el historial, el proyecto y las bases de datos. También intervino en las siguientes correcciones previas al registro de cuentas.

| Problema observado | Trabajo realizado con Codex |
| --- | --- |
| Configuración sensible escrita en el código | Lectura de variables de entorno y pruebas de configuración en `config/` (`1c19fe7`). |
| Datos de compradores en la base antigua | Preparación de `desarrollo.sqlite3` con el catálogo y sus imágenes, sin copiar información de compradores (`5f99f63`). |
| Una categoría o cantidad mal escrita podía provocar un error del servidor | Validación del filtro y del formulario de pedido en `views.py` y `forms.py` (`a5027a9`, `b7bc4fd`). |
| Si fallaba el registro del pedido, el stock quedaba descontado | Actualización condicional y transacción en `services.py` (`e8d8614`). |
| El comprobante mostraba el número interno del registro | Uso del código generado por el modelo en la plantilla (`27e0802`). |

Codex añadió pruebas en `Juegomania/tests.py` y `config/test_settings.py`. Se ejecutaron 15 pruebas sin fallos. En un ensayo separado con una copia de SQLite, dos compras simultáneas de la última unidad produjeron un pedido confirmado y otro rechazado. El stock terminó en cero.

La [auditoría inicial](docs/AUDITORIA_INICIAL.md) recoge la revisión de las migraciones, las imágenes, las cuentas y los permisos de Bodega. La comprobación de JWT se hizo en memoria, con un usuario temporal. La API del proyecto sigue pendiente.

El estudiante aún debe revisar el código, comprobar los permisos en el panel y practicar la explicación del control de stock y del tratamiento de los datos anteriores.

### 12 de diciembre de 2026 · Etapa 1 · Cuentas y sesiones

Se utilizó OpenAI Codex para implementar y probar el registro (`ace71af`) y las sesiones del sitio (`02f60ed`). El [plan de diez etapas](docs/ETAPAS.md) incluye una comprobación manual de estas pantallas.

- **Registro.** `RegistroForm` extiende `UserCreationForm` y admite únicamente los datos de la cuenta. Django valida las contraseñas y guarda su hash. La vista inicia sesión tras el alta para evitar pedir otra vez la contraseña.
- **Correo único.** El registro y la edición desde el panel normalizan el correo. La migración `0002_correo_unico` comprueba los registros anteriores antes de crear un índice único sobre el correo sin espacios exteriores y en minúsculas. Se admiten cuentas antiguas sin correo. Si otra solicitud toma el correo entre la validación y el guardado, el formulario muestra el conflicto.
- **Sesiones.** Se usaron `LoginView` y `LogoutView` de Django. El cierre exige POST con CSRF. Se comprueba el destino de retorno y se descarta la referencia a un comprobante anónimo al entrar en una cuenta.
- **Pruebas.** Codex añadió 12 pruebas de registro y 8 de sesiones. Pasaron las 35 pruebas del proyecto. En copias de las tres bases se aplicó y revirtió la migración sin perder datos. En otra copia, dos altas simultáneas con el mismo correo produjeron una cuenta y un error de campo.
- **Navegación.** Se verificó el flujo en Edge con una base temporal. Se revisaron las pantallas a 360 y 1366 píxeles de ancho. Se añadió un icono de dado para corregir una petición de icono que respondía 404.

Queda pendiente que el estudiante practique la comprobación manual y explique por qué el formulario y la base de datos validan el correo.

### 12 de diciembre de 2026 · Etapa 2 · Pedidos e integración

OpenAI Codex comparó ambas copias de Django en `main` con el historial local, integró el commit remoto `71169e8` en `84ff544` y añadió la prueba de estructura. El código activo queda en la raíz de Git. La [guía de despliegue](docs/DESPLIEGUE.md) distingue el estado del repositorio y la verificación pendiente del servicio público.

- En `2743676` se incorporaron el titular, el precio unitario y el cálculo del total. Se ensayó la migración y su reversión sobre copias de las tres bases. Los cinco pedidos históricos permanecen sin usuario y sin precio acreditados. La base de desarrollo compartida solo contiene el catálogo y los datos internos de Django.
- En `8e61c66` se restringió la compra a cuentas autenticadas. El detalle es público y el ingreso permite regresar al juego. El comprobante se consulta por titular y pedido.
- En `db55d33` se consolidaron las validaciones y la actualización de stock con una condición dentro de la transacción. Si falla la inserción, el descuento se revierte. La [prueba de concurrencia](pruebas/stock_concurrente.py) usa un archivo SQLite temporal y dos sesiones.

Pasaron 49 pruebas de Django y diez rondas de compras simultáneas. Se revisó el flujo local en Edge a 360 y 1366 píxeles, desde el registro hasta el comprobante y el cierre de sesión. Queda pendiente contrastar el directorio y el commit activos en el hosting con el sitio público.

### 12 de diciembre de 2026 · Etapa 3 · Historial, comprobantes y administración

OpenAI Codex revisó los 23 archivos de la subida `66599fa` y conservó su historial al integrar la rama en `6561767`. El proyecto integrado mantiene un solo `manage.py` en la raíz.

- `726a29c` añadió el comprobante individual. La vista busca por pedido y usuario autenticado. Conserva la ruta de la última compra y muestra la fecha local.
- `9bc88db` añadió **Mis pedidos** al menú y ordenó las compras de la cuenta por fecha descendente. Cada entrada lleva a su comprobante.
- `feeac64` añadió la cuenta, el total histórico y las búsquedas al listado administrativo. Se mantuvo la corrección del teléfono y se protegió el historial frente al borrado individual o masivo.

Codex preparó 17 pruebas nuevas. Pasaron las 66 pruebas del proyecto, incluida la creación de un juego con imagen desde el panel, su edición por Bodega y la compra desde el catálogo. Se usaron archivos y cuentas temporales. En Edge se revisaron el historial, la vista vacía, los comprobantes y la edición de un pedido. Al observar columnas fuera de la vista en escritorio, se ajustó la tabla y se verificó que las siete quedaran visibles a 1366 píxeles.

La [guía de la etapa 3](docs/ETAPAS.md) recoge las comprobaciones que puede repetir el estudiante. La validación del sitio público sigue pendiente.

### 12 de diciembre de 2026 · Etapas 4, 5 y 6

OpenAI Codex comparó los 25 archivos de la subida `34ea9c9` con la etapa 2 ya disponible e integró el historial en `c94ba65`. Se mantuvo el proyecto único en la raíz.

| Etapa | Trabajo realizado con Codex | Commits |
| --- | --- | --- |
| 4 | Instalación de Django REST Framework, categorías, juegos, imágenes absolutas y filtros de búsqueda combinables. | `a155da2`, `720110a`, `d8d05eb`, `bc0ddd5` |
| 5 | Emisión y renovación JWT, pedidos privados, creación con el servicio de stock, cambios parciales por personal y restricciones de métodos. | `ea54596`, `be14a26`, `d64e222`, `2aabd56`, `fa30964` |
| 6 | Comando de cuentas, separación de las bases, configuración HTTPS y pedidos sintéticos de demostración. | `082d0af`, `b3f5834`, `d7546d6` |

Se ejecutaron 124 pruebas de Django. Las 41 de la API incluyen JWT reales, comprobaciones de propiedad, cambios exclusivos de personal y métodos prohibidos. La prueba de concurrencia de `03cca1b` repitió diez veces cada combinación de clientes web y API. Cada una de las 30 rondas dejó una venta y cero unidades disponibles.

Se verificaron las cuatro cuentas de la pauta y la renovación de sus tokens en una copia temporal. El comando se ejecutó dos veces en cada base de desarrollo. La segunda ejecución conservó las cuentas, las cuatro compras y el stock. Se verificó la integridad de las bases y la existencia de las quince imágenes referenciadas. La base histórica se mantuvo intacta.

La simulación de producción dejó los avisos de HSTS W005 y W021 documentados en la [guía de despliegue](docs/DESPLIEGUE.md). El dominio, el directorio de arranque y la aplicación pública siguen pendientes. Para la defensa, el estudiante puede repetir los [controles de estas etapas](docs/ETAPAS.md) y explicar la diferencia entre la sesión web y la autenticación de la API.

Al terminar el bloque, Codex verificó los 22 archivos de la nueva subida `517b7eb` y conservó su historial. Coincidían con la etapa 3 ya integrada, la guía, las capturas y el paquete local de esa entrega.

### 12 de diciembre de 2026 · Etapas 7, 8 y 9

OpenAI Codex contrastó la especificación preparada con ChatGPT con la pauta y el código del proyecto. Generó y modificó plantillas, vistas, configuración, pruebas, comandos de gestión y documentación. Las comprobaciones descritas aquí se ejecutaron con ayuda de Codex.

- **Tienda y errores.** La búsqueda web en SQLite podía omitir «Dominó» al escribir «DOMINÓ». En `a87e083` la vista pasó a buscar texto literal escapado sin distinguir mayúsculas, como la API. Se ajustaron la presentación de las portadas y la información de stock, edad y jugadores. Se probaron las páginas 404 y 500 con depuración desactivada y las respuestas JSON de la API.
- **Archivos y despliegue.** En `3bac430`, `7f0bbf7` y `b08cf95` se separaron los estáticos, las portadas y SQLite, se añadió `comprobar_recursos` y se prepararon la instalación WSGI y el verificador HTTPS. Se eligió conservar los datos fuera de la carpeta de código para que las actualizaciones no sustituyan las compras ni las portadas.
- **Historial.** La subida `4de490d` dejó otra vez el código nuevo en una subcarpeta de GitHub. Se cotejaron los 26 archivos y se conservó su historial en `37cc569`. El árbol local integrado contiene una sola aplicación. La base privada de trabajo quedó fuera de ese árbol.
- **Documentación.** Codex redactó el [README](README.md), los ejemplos para Thunder Client, la [guía de defensa](docs/GUIA_DEFENSA.md), esta declaración y la [matriz de cumplimiento](docs/CUMPLIMIENTO_RUBRICA.md). Los ejercicios de la guía sirven para practicar antes de la revisión individual.

En un entorno virtual nuevo se instalaron únicamente las dependencias de `requirements.txt`. Pasaron 131 pruebas de Django y las 30 rondas de concurrencia. Se comprobaron cinco archivos estáticos esenciales y las quince portadas vinculadas al catálogo. En un ensayo local por HTTPS con `DEBUG=False`, se revisaron las vistas de 360 y 1366 píxeles, el registro, la compra, la privacidad del comprobante y la carga de una imagen en el panel. Al reiniciar el proceso, se conservaron la compra y la portada. Este ensayo usó datos temporales.

El estudiante debe revisar los ejemplos y las decisiones técnicas, confirmar los integrantes, comprobar el envío a la rama correcta y probar el alojamiento público con las cuentas de la pauta. Se mantienen pendientes la URL real y las pruebas en el servidor. La revisión presencial debe realizarse de manera individual y sin IA.
