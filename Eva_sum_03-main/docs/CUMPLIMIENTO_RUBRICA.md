# Juego Manía · Matriz de cumplimiento TI3041

**Corte del 12 de diciembre de 2026, etapa 9.** Los puntajes indican el máximo de cada criterio. La calificación corresponde al docente. La exigencia es del 60 %. La inasistencia a la defensa individual implica nota **1,0 en toda la evaluación**.

El taller se entrega por AAI con los enlaces al repositorio y al sitio público antes del **domingo 13 de diciembre de 2026 a las 23:59, hora de Chile**. Se evalúa el último commit enviado a tiempo. La defensa se realiza el 14 o el 15 de diciembre según el turno individual.

| Bloque | Máximo | Resultado comprobable al cierre de esta revisión |
| --- | ---: | --- |
| Aplicación | 40 | Funciones web y API comprobadas en local. Instalación ensayada por HTTPS en el equipo. Falta el servidor público. |
| Repositorio | 20 | Historial integrado localmente, concentrado el 12 de diciembre. Falta verificar el envío de la rama y confirmar los integrantes. |
| Revisión presencial | 40 | Material de estudio preparado. Las tres respuestas siguen sin evaluar. |

## Aplicación

### 1. Cuentas y registros propios en el sitio · 10 puntos

- **Requisito y estado.** Comprobado en local. Registro con correo único, ingreso y salida, menú según la sesión, retorno al juego, compra autenticada, historial propio y comprobantes protegidos.
- **Archivos y commits.** [Formularios](../Juegomania/forms.py), [vistas](../Juegomania/views.py), [modelos](../Juegomania/models.py), [servicio](../Juegomania/services.py) y [panel](../Juegomania/admin.py). `ace71af`, `02f60ed`, `2743676`, `8e61c66`, `db55d33`, `726a29c`, `9bc88db`, `feeac64` y `a87e083`.
- **Pruebas y resultados.** En `Juegomania/` pasaron `test_registro`, `test_sesiones`, `tests`, `test_servicios`, `test_historial`, `test_admin` y `test_presentacion`. Se probó el alta de un juego con portada, su edición, venta y comprobante. En el navegador dos unidades del juego 2 sumaron $40.000 CLP y otra cuenta recibió 404 al abrir la compra.
- **Límite y tarea.** Los pedidos históricos sin dueño acreditado siguen sin asignarse. Repetir el flujo en el sitio público con cuentas ficticias.

### 2. API pública de lectura · 10 puntos

- **Requisito y estado.** Comprobado en local. Listas y detalles JSON sin token, juegos visibles, imágenes absolutas, búsqueda y categoría combinables, 404 para objetos ausentes u ocultos y escritura protegida.
- **Archivos y commits.** [Rutas](../Juegomania/api/urls.py), [vistas](../Juegomania/api/views.py) y [serializadores](../Juegomania/api/serializers.py). `a155da2`, `720110a`, `d8d05eb`, `bc0ddd5` y `fa30964`.
- **Pruebas y resultados.** Pasaron `test_api_publica` y `test_api_metodos`. El verificador HTTPS local recibió cinco categorías y catorce juegos con imágenes. El juego oculto quedó fuera y el agotado siguió visible.
- **Límite y tarea.** La dirección absoluta depende del dominio y del esquema detectado en el servidor. Repetir las [consultas de catálogo](API.md) con la URL pública.

### 3. API privada con JWT · 10 puntos

- **Requisito y estado.** Comprobado en local. Acceso de 30 minutos, renovación de 24 horas, pedidos del titular, validaciones y descuento de stock compartidos, PATCH para personal y eliminación bloqueada.
- **Archivos y commits.** [Configuración](../config/settings.py), [API](../Juegomania/api/views.py), [validación](../Juegomania/api/serializers.py) y [compra](../Juegomania/services.py). `ea54596`, `be14a26`, `d64e222`, `2aabd56`, `fa30964` y `03cca1b`.
- **Pruebas y resultados.** Pasaron `test_jwt`, `test_api_pedidos`, `test_api_crear_pedido`, `test_api_staff` y `test_api_metodos`. Se verificaron 201 al comprar, 400 por cantidad inválida, 401 sin token, 403 para cambios de clientes, 404 en compras ajenas y 405 al eliminar. Las [30 rondas simultáneas](../pruebas/stock_concurrente.py) dejaron una venta por última unidad.
- **Límite y tarea.** SQLite se probó en archivos locales temporales. Repetir la renovación, los permisos y las compras en la instalación del proveedor.

### 4. Despliegue y seguridad · 10 puntos

- **Requisito y estado.** **Publicación pendiente.** Se necesita una URL HTTPS operativa con tienda, panel, estilos, imágenes, API, usuarios de evaluación, depuración desactivada, clave privada, hosts y CSRF configurados y enlace en el README.
- **Archivos y commits.** [Ajustes](../config/settings.py), [cuentas](../Juegomania/management/commands/seed_demo.py), [verificación de recursos](../Juegomania/management/commands/comprobar_recursos.py), [instalador](../despliegue/preparar.py), [WSGI](../despliegue/pythonanywhere_wsgi.py) y [verificador HTTPS](../despliegue/verificar_publicacion.py). `082d0af`, `b3f5834`, `d7546d6`, `3bac430`, `7f0bbf7` y `b08cf95`.
- **Pruebas y resultados.** Pasaron `test_settings`, `test_despliegue`, `test_recursos` y `test_seed_demo`. Ensayo local con `DEBUG=False`, cuatro cuentas, grupo Bodega y dos pedidos por cliente. Los registros y la portada subida sobrevivieron al reinicio local. `check --deploy` mantuvo W005 y W021 por las decisiones de HSTS sobre subdominios y precarga.
- **Límite y tarea.** Faltan acceso al alojamiento y URL real. Ejecutar los [22 controles de publicación](DESPLIEGUE.md) y registrar el enlace en el [README](../README.md). Mantener el panel accesible para el docente, aislar la demostración y retirar el acceso compartido al finalizar la evaluación.

## Repositorio

### 5. Un commit por funcionalidad · 5 puntos

- **Requisito y estado.** Trabajo dividido por función en la rama local. Las cargas de archivos hechas desde la web agrupan cambios de varias funciones.
- **Archivos y commits.** [Plan por etapas](ETAPAS.md), [rutas de la API](../Juegomania/api/urls.py) y archivos de cada función. Ejemplos de registro, historial y JWT en `ace71af`, `9bc88db` y `ea54596`. Integraciones en `77a2850` y `37cc569`.
- **Pruebas y resultados.** `git log --oneline` permite identificar las funciones. `config.test_estructura` y `git ls-tree -r --name-only main` confirman una aplicación en la raíz local.
- **Límite y tarea.** En GitHub, `4de490d` todavía contiene dos proyectos. Publicar los commits por Git desde una cuenta autorizada y comprobar la raíz remota.

### 6. Avance repartido en el tiempo · 5 puntos

- **Requisito y estado.** Evidencia parcial. La pauta exige trabajo progresivo desde la clase del enunciado. El historial del taller se concentra en una fecha.
- **Archivos y commits.** Historial de Git y [auditoría inicial](AUDITORIA_INICIAL.md). Referencias `fcca847`, `61fc8c6`, `2443a47`, `8191191` y `6a5e790`.
- **Pruebas y resultados.** `git log --format="%ad %s" --date=short fcca847..main` sitúa los cambios posteriores a la Sumativa 3 el 12 de diciembre. El commit anterior del 15 de noviembre pertenece a otra evaluación.
- **Límite y tarea.** Falta evidencia de avance el 30 de noviembre y en varios días. Conservar el historial auténtico y las fechas de cualquier trabajo restante.

### 7. Mensajes y autoría · 5 puntos

- **Requisito y estado.** Mensajes descriptivos en las funciones locales. La participación individual de cada integrante requiere confirmación.
- **Archivos y commits.** Historial Git e integrantes del [README](../README.md). Comparar los cambios identificables en `d64e222` y `2aabd56` con las cargas generales `517b7eb` y `4de490d`.
- **Pruebas y resultados.** `git log --format="%h %an %s" fcca847..main` muestra dos identidades de autor y varias cargas tituladas por etapa. Esos nombres por sí solos no identifican de forma fiable a los integrantes ni su aporte.
- **Límite y tarea.** Confirmar los nombres reales y, si es en pareja, revisar los aportes hechos desde cada cuenta. Mantener la autoría original.

### 8. Contenido y declaración de IA · 5 puntos

- **Requisito y estado.** Contenido comprobado en la rama local. Se requiere el repositorio público del taller con base de desarrollo, imágenes, dependencias y declaración de IA, libre de entornos, cachés y claves del servidor.
- **Archivos y commits.** `desarrollo.sqlite3`, `media/juegos/`, [dependencias](../requirements.txt), [exclusiones](../.gitignore), [README](../README.md) y [uso de IA](../USO_IA.md). `5f99f63`, `d7546d6`, `6a5e790` y `473b9bd`.
- **Pruebas y resultados.** Instalación limpia y `pip check` correctos. Se revisaron el árbol de Git, la integridad de SQLite, las 15 portadas referenciadas y la declaración de la Sumativa 3. La versión integrada excluye `.env`, `db.sqlite3`, `local.sqlite3` y el entorno virtual.
- **Límite y tarea.** El historial anterior contiene una clave antigua y datos de contacto. Rotar esa clave donde se usara y desplegar desde el archivo revisado del commit actual. Verificar el contenido final en GitHub.

## Revisión presencial individual

### 9. Pregunta de implementación · 15 puntos

- **Requisito y estado.** Pendiente de evaluación. Explicar el recorrido de una función o cómo implementar un cambio concreto.
- **Archivos y commits.** [Guía, bloques 1 y 4](GUIA_DEFENSA.md#implementacion), [vistas](../Juegomania/views.py) y [servicio](../Juegomania/services.py). `db55d33`, `726a29c` y `bb87059`.
- **Pruebas y resultados.** `test_servicios` y `test_historial` verifican los ejemplos. Hay 17 preguntas de implementación y cuatro cambios hipotéticos.
- **Límite y tarea.** La preparación oral está por comprobar. Ensayar cómo se identifica al titular y qué ocurre al comprar la última unidad.

### 10. Pregunta de decisión técnica · 15 puntos

- **Requisito y estado.** Pendiente de evaluación. Justificar la solución elegida y explicar qué problema previene.
- **Archivos y commits.** [Guía, bloque 2](GUIA_DEFENSA.md#decisiones), [modelo](../Juegomania/models.py) y [servicio](../Juegomania/services.py). `2743676`, `db55d33` y `bb87059`.
- **Pruebas y resultados.** `test_api_crear_pedido` cubre la reversión del descuento cuando falla la inserción. La guía propone 15 preguntas sobre decisiones reales.
- **Límite y tarea.** Falta la respuesta individual. Practicar por qué se guarda el precio histórico y por qué se necesita la transacción.

### 11. Pregunta de conceptos aplicados · 10 puntos

- **Requisito y estado.** Pendiente de evaluación. Definir un concepto y relacionarlo con una operación concreta de la tienda.
- **Archivos y commits.** [Guía, bloque 3](GUIA_DEFENSA.md#conceptos), [ajustes](../config/settings.py) y [API](../Juegomania/api/views.py). `02f60ed`, `ea54596` y `bb87059`.
- **Pruebas y resultados.** `test_sesiones` y `test_jwt` respaldan los ejemplos sobre cookies, CSRF y tokens. Hay 19 preguntas de conceptos aplicados.
- **Límite y tarea.** Falta la defensa. Practicar una respuesta por bloque en un máximo total de cinco minutos, sin IA, ayuda de terceros ni mostrar el código.
