# Juego Manía · Guía para la revisión presencial

La revisión es individual y dura **cinco minutos como máximo**. El docente hace tres preguntas. Durante la defensa debes responder sin IA, sin ayuda de terceros y sin mostrar el código. Usa esta guía para ensayar antes.

| Pregunta | Puntaje máximo | Qué conviene explicar |
| --- | ---: | --- |
| [Implementación](#implementacion) | 15 | Qué hace la persona, qué revisa Django y qué resultado obtiene. |
| [Decisiones técnicas](#decisiones) | 15 | Qué problema resolviste, por qué elegiste esa solución y qué pasaría si faltara. |
| [Conceptos aplicados](#conceptos) | 10 | Qué significa el concepto y dónde se ve en una compra real. |

Elige una pregunta de cada bloque. Tapa la respuesta y habla entre **30 y 60 segundos**. Deja tiempo para escuchar las preguntas y aclarar dudas. Al terminar, revisa el [mapa de archivos y pruebas](#mapa). Los nombres técnicos sirven para ubicar la implementación durante el estudio. En la revisión basta con explicar el recorrido con tus palabras.

**Un caso para recordar.** Quedan dos unidades de un juego a $15.000. Compras ambas y recibes un comprobante por $30.000. Después, Bodega cambia el precio a $18.000. Tu comprobante sigue en $30.000, el juego aparece agotado y otra cuenta obtiene un 404 si intenta abrir tu enlace. Con este ejemplo puedes explicar stock, precio histórico y privacidad.

<a id="implementacion"></a>
## 1. Implementación de funcionalidades

### 1.1. ¿Qué pasa cuando una persona se registra?

En `/registro/`, la persona ingresa su nombre de usuario, nombre, correo y la contraseña dos veces. `registro_view` entrega esos datos a `RegistroForm`. Si hay un error, la pantalla indica qué campo corregir. Si todo está bien, Django guarda la cuenta, inicia la sesión y vuelve al destino permitido o al catálogo. El formulario público no permite otorgarse permisos de personal.

### 1.2. ¿Cómo evitas que dos cuentas usen el mismo correo?

`validar_correo` quita los espacios de los extremos, pasa el correo a minúsculas y revisa si ya existe. La migración `0002_correo_unico` además crea un índice único sobre el correo normalizado en SQLite. Si dos solicitudes pasan la primera revisión al mismo tiempo, la base impide guardar el duplicado. La vista vuelve a validar para mostrar el conflicto en el formulario.

### 1.3. ¿Cómo vuelve una persona al juego después de iniciar sesión?

El enlace de ingreso conserva la dirección del detalle en `next`. `InicioSesionView` usa la autenticación de Django y valida el destino para evitar enviar al usuario a otro sitio. Al ingresar, limpia la referencia a un comprobante anterior. Si la persona venía a comprar, vuelve al juego y debe confirmar el pedido. Iniciar sesión por sí solo nunca descuenta stock.

### 1.4. ¿Qué impide comprar sin iniciar sesión?

Cualquiera puede abrir el detalle de un juego visible. Si hay stock, un visitante ve la invitación a ingresar. Aunque intente enviar directamente el formulario, `detalle_juego_view` comprueba la sesión en el servidor y lo redirige al ingreso. Además, el formulario lleva protección CSRF. Una solicitud sin el token requerido se rechaza antes de guardar la compra.

### 1.5. ¿Quién decide a nombre de quién queda el pedido?

La vista toma la identidad de `request.user`. El formulario web solo pide teléfono y cantidad, y la ruta identifica el juego. El servicio `crear_pedido` comprueba que la cuenta siga activa y obtiene su nombre y correo desde la base. En la API también usa la cuenta autenticada. Si el cliente intenta enviar otro propietario por JSON, el servidor rechaza el campo.

### 1.6. ¿Qué ocurre si pido cinco unidades y solo quedan dos?

Cinco es el máximo permitido por pedido. El formulario muestra como máximo dos porque conoce el stock al abrir la página. Si alguien modifica el formulario, `validar_cantidad` revisa el rango de uno a cinco y `_descontar_stock` exige suficientes unidades en la base. En este caso la compra falla, siguen quedando dos unidades y no se crea el pedido.

### 1.7. ¿Cómo evitas vender dos veces la última unidad?

`_descontar_stock` hace una sola actualización condicionada. Busca el juego por su identificador, exige que siga disponible y que tenga suficientes unidades. La base resta la cantidad al stock actual usando una expresión `F`. Si dos personas quieren la última unidad, solo una actualización puede descontarla. La otra afecta cero filas y el servicio informa que se agotó.

### 1.8. ¿Qué pasa si se descuenta stock y falla el guardado del pedido?

`crear_pedido` agrupa el descuento y el guardado dentro de `transaction.atomic`. Si la inserción produce un error de integridad, la excepción sale del bloque y Django revierte el descuento. La vista informa un conflicto 409. En la web, el identificador del último comprobante solo se actualiza al tener éxito, así que sigue apuntando a la compra anterior.

### 1.9. ¿Cómo se conserva el monto original de la compra?

El servicio lee el precio del juego durante la transacción y lo guarda como `precio_unitario`. La propiedad `Pedido.total` multiplica ese precio por la cantidad. Si compro dos unidades a $15.000, el total queda en $30.000 aunque después cambie el catálogo. Para pedidos antiguos sin precio registrado, el panel indica que falta ese dato. Usar el precio actual inventaría un monto histórico.

### 1.10. ¿Cómo funciona Mis pedidos?

`mis_pedidos_view` exige sesión y consulta los pedidos ligados a la cuenta actual. Trae también cada juego y ordena primero por fecha descendente y después por identificador para desempatar. La plantilla muestra la portada, el código, la cantidad y el total en pesos chilenos. Un juego que después se oculta del catálogo sigue apareciendo en el historial de quien lo compró.

### 1.11. ¿Qué pasa si alguien cambia el número del comprobante en la dirección?

`comprobante_view` tiene dos entradas. `/comprobante/` recupera el último pedido de la sesión y `/comprobante/<id>/` permite volver a uno anterior. En ambos casos, Django busca el identificador junto con el usuario autenticado. Si otra persona copia el enlace, obtiene 404. Incluso alguien del personal queda sujeto a esa comprobación cuando usa la tienda.

### 1.12. ¿Qué puede consultar el público por la API?

Las rutas de categorías y juegos permiten consultar listas y detalles sin iniciar sesión. `CatalogoAPI.get_queryset` deja al público solo los juegos marcados como disponibles. Un juego visible con cero unidades aparece como agotado. Un juego oculto queda fuera del listado y su detalle responde 404. Con un token de personal se puede consultar ese juego para volver a habilitarlo.

### 1.13. ¿Cómo combinas búsqueda y categoría?

En la web, `catalogo_view` recibe `q` y `categoria`. En la API puedo pedir `/api/juegos/?categoria=2&buscar=islas`. `FiltrosJuegoSerializer` revisa los parámetros y `ListaJuegos` aplica ambos filtros sobre los juegos que puedo ver. La búsqueda trata el texto como literal e ignora diferencias de mayúsculas. Una categoría mal escrita da 400 en la API. Una categoría válida sin coincidencias devuelve una lista vacía.

### 1.14. ¿Cómo obtienes y renuevas el acceso a la API?

Envío las credenciales por POST a `/api/token/`. Si son válidas, SimpleJWT entrega un token de acceso de treinta minutos y uno de renovación de un día. Uso el primero para consultar mis pedidos. Si vence, envío el segundo a `/api/token/refresh/` y recibo un nuevo acceso. Si también venció la renovación, debo autenticarme nuevamente.

### 1.15. ¿Qué debe enviar una aplicación para comprar?

Debe enviar un POST a `/api/pedidos/` con el token de acceso y un objeto JSON que contenga el identificador del juego, el teléfono y la cantidad. `NuevoPedidoSerializer` comprueba los tipos y rechaza campos adicionales, como un precio inventado. `ListaPedidos.post` llama a `crear_pedido`. Al confirmar la compra responde 201 con el pedido, el precio unitario y el total.

### 1.16. ¿Cómo limitas los cambios de juegos al personal?

Para un PATCH en `/api/juegos/<id>/`, `DetalleJuego.get_permissions` exige `IsAdminUser`. Un cliente con token válido recibe 403. El personal puede cambiar precio, stock y disponibilidad. `CambiosJuegoSerializer` valida los campos y la vista actualiza únicamente los que llegaron. Así, al corregir un precio se conserva cualquier descuento de stock realizado por otra compra.

### 1.17. ¿Cómo preparas las cuentas y compras de evaluación sin duplicar ventas?

El comando `seed_demo` verifica las identidades y los permisos del grupo Bodega. Si encuentra una cuenta incompatible, detiene la operación. `completar_pedidos` cuenta las compras de cada cliente activo y agrega solo las que faltan para llegar a dos. Elige juegos disponibles con stock y portada, y usa el servicio de compra. Si el cliente ya compró tres veces, conserva las tres compras.

<a id="decisiones"></a>
## 2. Decisiones técnicas

### 2.1. ¿Por qué conservaste Django tradicional?

El proyecto ya tenía modelos, plantillas, administración y un catálogo que funcionaba. Mantenerlos permitió agregar el registro y el historial sin rehacer la tienda. Por ejemplo, `catalogo_view` prepara los juegos y `catalogo.html` presenta los resultados. Quien entra desde el navegador puede completar una compra con formularios y sesiones de Django sin tener que administrar tokens.

### 2.2. ¿Qué aporta Django REST Framework si ya tienes la tienda?

Permite que otra aplicación consulte el catálogo o compre con datos estructurados. DRF se encarga de leer JSON, aplicar permisos y construir respuestas HTTP. Por ejemplo, `ListaPedidos` valida la entrada y devuelve datos del pedido, mientras la vista web redirige al comprobante. Las dos interfaces llegan a los mismos modelos y aplican la misma regla de stock.

### 2.3. ¿Por qué elegiste UserCreationForm?

Ya resuelve tareas delicadas del registro, como comprobar que coincidan las dos contraseñas, aplicar los validadores configurados y guardar la contraseña mediante el mecanismo de Django. En `RegistroForm` agregué el nombre y la revisión del correo único. Limitar expresamente los campos del formulario también impide que alguien use el registro público para marcar su cuenta como personal.

### 2.4. ¿Por qué reutilizaste la autenticación de Django?

El mismo usuario puede entrar a la tienda y solicitar tokens para la API. Django ya administra cuentas activas, contraseñas y grupos. Si se desactiva una cuenta, se puede comprobar que el ingreso falla y que tampoco se emiten tokens nuevos. Mantener una sola identidad facilita determinar quién compró, aunque el pedido se haya enviado por otro canal.

### 2.5. ¿Por qué relacionaste Pedido con User si ya guardabas el correo?

El correo es un dato de contacto que puede cambiar. La relación con la cuenta identifica al titular de manera estable. El nombre y el correo guardados en la compra conservan la información de ese momento. En los pedidos antiguos faltaba una identidad verificada, así que quedaron sin titular. Asignarlos automáticamente por correo podría revelar compras a una persona equivocada.

### 2.6. ¿Por qué hay un servicio de compra compartido?

Una cuenta puede comprar desde la web o desde la API. Si cada vista aplicara sus propias reglas, se podría aceptar una cantidad por un canal y rechazarla por otro. `crear_pedido` centraliza la validación de cuenta, cantidad, teléfono, precio y stock. Hasta la carga de demostración utiliza el mismo servicio, por lo que sus compras también descuentan unidades.

### 2.7. ¿Por qué usaste transaction.atomic si ya verificas el stock?

La actualización condicionada resuelve la competencia por las unidades disponibles. Después de descontar aún podría fallar la creación del pedido. La transacción protege la operación completa y permite recuperar las unidades si algo falla. En SQLite, la primera consulta dentro del bloque es la escritura condicionada. Para comprobar ambas situaciones hay pruebas de fallo de inserción y de compras simultáneas.

### 2.8. ¿Por qué filtrar los pedidos mediante request.user desde el inicio?

El servidor ya conoce la cuenta autenticada. Si aceptara un dueño indicado en la URL, una persona podría intentar consultar las compras de otra. `PedidosPropios.get_queryset` parte de la relación de esa cuenta y reutiliza la consulta para el listado y el detalle. El historial web sigue el mismo criterio. Una cuenta del personal tampoco obtiene un historial general por estas rutas.

### 2.9. ¿Por qué un pedido ajeno devuelve 404 y un cambio de juego prohibido devuelve 403?

El pedido pertenece al historial privado de otra persona. Al buscarlo dentro de mis pedidos, el resultado es el mismo que si ese número no existiera. Eso evita confirmar compras ajenas. En cambio, un cliente puede conocer un juego público y carecer del permiso para editarlo. En ese caso el 403 explica que su cuenta no puede realizar esa acción.

### 2.10. ¿Por qué restringiste los métodos HTTP?

Cada ruta ofrece las operaciones que el taller requiere. Puedo consultar mis pedidos y crear uno, pero editar después su cantidad dejaría el descuento de stock inconsistente. Por eso el detalle de pedido solo permite lectura. En `test_api_metodos.py` se prueba que incluso un superusuario autenticado recibe 405 al intentar eliminar su propio pedido por la API.

### 2.11. ¿Por qué revisas is_staff en la API si existe el grupo Bodega?

La pauta pide que el personal pueda hacer cambios parciales de juegos. `IsAdminUser` comprueba la marca de personal y permite trabajar sin ser superusuario. El panel de Django aplica además permisos por modelo. El grupo Bodega conserva los de ver y modificar juegos y pedidos. En el panel, al editar un pedido, solo queda habilitado el teléfono.

### 2.12. ¿Por qué el token de acceso dura treinta minutos?

Es el tiempo exigido por la pauta y limita cuánto tiempo sigue siendo útil un acceso extraviado. Para continuar sin ingresar la contraseña a cada rato, el cliente puede renovar el acceso durante un día con el segundo token. En `test_jwt.py` se resta la hora de emisión de la de expiración. El resultado esperado es de 1.800 segundos para el acceso.

### 2.13. ¿Por qué desactivas DEBUG en producción?

Las páginas de diagnóstico son útiles mientras desarrollo, pero frente a un error podrían mostrar rutas internas y detalles de la aplicación. En `config/settings.py`, la depuración queda desactivada por defecto. Con esa configuración se exige una lista concreta de hosts, se redirige a HTTPS y se usan cookies seguras. Las pruebas comprueban que un valor ambiguo de la variable tampoco active la depuración.

### 2.14. ¿Por qué guardas la clave secreta fuera de Git?

Django utiliza esa clave para firmar información. Si se publica en un commit, puede seguir en el historial incluso después de quitarla del archivo actual. Por eso cada entorno recibe su propia clave y la configuración falla si falta. Si una clave estuvo expuesta, corresponde reemplazarla donde se usó. El archivo de ejemplo sirve para identificar las variables necesarias.

### 2.15. ¿Por qué necesitas almacenamiento persistente?

SQLite guarda cuentas, compras y stock en un archivo. Las portadas subidas al panel viven en otra carpeta. Si el alojamiento reemplaza esos archivos al publicar una actualización, se pierde información o quedan imágenes rotas. Por eso se configuran `SQLITE_PATH` y `MEDIA_ROOT` en ubicaciones persistentes. Para verificarlo crearía un pedido y subiría una portada de prueba, reiniciaría el servicio y volvería a consultarlos.

<a id="conceptos"></a>
## 3. Conceptos aplicados

### 3.1. ¿Qué es MVT y cómo se ve en la portada?

MVT significa modelo, vista y plantilla. El modelo `Juego` describe los datos de cada juego. La vista `catalogo_view` recibe la petición, lee los filtros y elige los juegos visibles. La plantilla `catalogo.html` usa esos datos para dibujar las tarjetas. Si cambio el diseño de una tarjeta puedo trabajar en la plantilla sin alterar la regla que filtra los juegos.

### 3.2. ¿Qué hace el ORM?

El ORM traduce consultas hechas con objetos de Python a operaciones de base de datos. En el catálogo puedo pedir los juegos disponibles y traer su categoría mediante `select_related`. Así Django obtiene ambos datos en una consulta y evita consultar cada categoría por separado. Una prueba de la API cuenta las consultas al generar el listado público completo.

### 3.3. ¿Qué es una migración?

Es una secuencia versionada de operaciones que lleva la base de datos de una estructura a otra. Aquí la migración `0002` agrega el índice de correo y la `0003` incorpora el titular y el precio de compra. Los pedidos antiguos conservan sus datos y dejan esos campos desconocidos. Revertir la última migración después de recibir compras nuevas eliminaría esas columnas, por eso se requiere respaldo.

### 3.4. ¿Cómo explicarías una ForeignKey con un pedido?

Es una clave que enlaza una fila con otra. Cada pedido nuevo apunta a una cuenta y a un juego, y una cuenta puede tener muchos pedidos. La relación inversa se llama `pedidos`, de ahí que pueda consultar las compras del usuario conectado. La opción `PROTECT` evita que Django borre un juego o una cuenta si todavía tienen pedidos vinculados.

### 3.5. ¿Qué significa aplicar hashing a una contraseña?

Django combina la contraseña con un valor aleatorio y calcula un resultado mediante un algoritmo pensado para guardar contraseñas. Cuando alguien intenta entrar, comprueba la clave ingresada contra ese resultado. No necesita recuperar la contraseña original. Las pruebas del registro verifican que Django pueda comprobarla y que el valor almacenado sea distinto del texto ingresado.

### 3.6. ¿Qué relación hay entre una sesión y una cookie?

La sesión permite recordar información entre peticiones. En esta tienda Django conserva los datos de sesión en el servidor y el navegador envía una cookie con el identificador. Así se reconoce al usuario y se puede recordar el último pedido. Cuando se cierra la sesión se pierde ese acceso. La API privada, por su parte, exige un token aunque el navegador mantenga una sesión iniciada.

### 3.7. ¿Qué problema resuelve CSRF?

Un navegador puede enviar automáticamente la cookie de sesión al sitio aunque la solicitud se origine desde otra página. La protección CSRF ayuda a impedir que otra página aproveche una sesión abierta para realizar una compra. La plantilla del detalle incluye un token y el middleware de Django lo valida. La prueba envía un formulario sin ese token y comprueba el 403 y la ausencia de pedidos.

### 3.8. ¿Cómo distingues autenticación, autorización y permisos?

La autenticación identifica a la cuenta mediante la sesión o el JWT. La autorización decide si puede realizar una acción concreta. Los permisos son las reglas que permiten tomar esa decisión. Por ejemplo, una persona autenticada puede consultar su historial. Si intenta cambiar el stock por la API, `IsAdminUser` comprueba si es personal. Un cliente común recibe 403 aunque su identidad sea válida.

### 3.9. ¿Qué es JSON y por qué importa el tipo de cada dato?

JSON es un formato de intercambio que permite enviar objetos, listas, números, textos y valores booleanos. En la API de compras, la cantidad debe llegar como un número entero y el teléfono como texto, lo que permite conservar ceros iniciales. `EntradaJSON` comprueba los tipos. Si alguien manda la cantidad entre comillas o usa un booleano, recibe un error de validación.

### 3.10. ¿Cómo se aplica REST en Juego Manía?

La API organiza los datos en recursos identificados por direcciones. Por ejemplo, `/api/pedidos/` representa la colección de pedidos de la cuenta. Con GET consulto esa colección y con POST agrego una compra. En la dirección de un juego concreto, el personal usa PATCH para cambiar parte de sus datos. Los estados HTTP indican el resultado de cada operación.

### 3.11. ¿Qué hace un serializer?

Define qué datos entran o salen de la API y cómo se validan. `NuevoPedidoSerializer` admite únicamente juego, teléfono y cantidad. Al terminar, `PedidoSerializer` presenta el código, el precio guardado y el total calculado, entre otros datos. Esa separación permite devolver información útil del pedido sin darle al cliente la posibilidad de fijar el precio que va a pagar.

### 3.12. ¿Qué es APIView y qué diferencia hay con un ViewSet?

`APIView` es la base de DRF para procesar solicitudes, autenticación, permisos y respuestas. Aquí usamos vistas genéricas derivadas de ella. `ListAPIView` resuelve listados y `RetrieveAPIView` recupera un elemento. Un `ViewSet` agruparía varias acciones de un recurso en una clase. En Juego Manía las rutas se declaran directamente en `api/urls.py`, con métodos específicos para cada vista.

### 3.13. ¿Qué es un JWT y cómo sabes si es válido?

Es un token con información firmada, como el identificador de la cuenta y el vencimiento. La firma permite detectar alteraciones. Quien tiene el token puede leer su contenido, así que no se incluye la contraseña. `JWTAuthentication` verifica el token de acceso e identifica a la cuenta. Las pruebas comprueban que una firma incorrecta o un acceso vencido produzcan 401 al consultar pedidos.

### 3.14. ¿Cómo usas Authorization, el access token y el refresh token?

En cada petición privada envío la cabecera `Authorization: Bearer <access>`. El token de acceso acredita la identidad para esa operación. El token de renovación tiene otra finalidad y se envía en el cuerpo de la petición de renovación. Si intento consultar mis compras poniendo el token de renovación en la cabecera, SimpleJWT rechaza la solicitud aunque el token siga vigente.

### 3.15. ¿Cómo se relacionan transacción y atomicidad?

La transacción agrupa operaciones de la base. La atomicidad significa que se confirman todas juntas o se revierten si la operación falla. En una venta, descontar unidades y registrar la compra deben ocurrir juntos. Para probarlo se fuerza un error al insertar el pedido y se revisa que el stock vuelva al valor inicial. La competencia por la última unidad se prueba aparte.

### 3.16. ¿Cómo interpretarías los códigos HTTP de la API?

Una consulta correcta devuelve 200 y una compra creada devuelve 201. Una cantidad inválida da 400. Si falta el token en una ruta privada, llega 401. Un cliente que intenta editar un juego recibe 403 y un pedido ajeno da 404. Con acceso válido, un método bloqueado da 405. Si ocurre un conflicto de integridad al guardar la compra, se responde 409.

### 3.17. ¿Qué es una variable de entorno?

Es un valor que el proceso recibe al ejecutar la aplicación. Permite usar la misma versión del programa con configuraciones distintas. Por ejemplo, `SQLITE_PATH` determina qué archivo usa Django. La función `env` consulta primero el entorno del proceso y luego el archivo local. Las pruebas cambian valores de manera temporal para comprobar esa prioridad sin depender de las claves reales.

### 3.18. ¿Cómo distingues archivos estáticos y multimedia?

El ícono del dado y la hoja de estilos del panel forman parte del proyecto. `collectstatic` reúne esos estáticos en `STATIC_ROOT` para servirlos bajo `/static/`. Las portadas que se suben desde el panel se guardan bajo `MEDIA_ROOT` y se consultan por `/media/`. Al desplegar puedo regenerar los estáticos. Las portadas deben conservarse y respaldarse.

### 3.19. ¿Qué hacen HTTPS y WSGI al publicar la tienda?

HTTPS protege la comunicación entre el cliente y el servidor, por donde viajan las cookies y los tokens. El alojamiento previsto ejecuta Django mediante WSGI, cargando `application` desde `config/wsgi.py`. Los estáticos y las imágenes tienen rutas separadas. Para verificar la publicación comprobaría la redirección a HTTPS, el ingreso y la carga de una portada desde el navegador y desde la API.

## 4. Cambios pequeños para ensayar

Son ejercicios hipotéticos. La versión del taller conserva las reglas de la pauta.

### 4.1. Si el máximo subiera de cinco a seis unidades, ¿qué cambiarías?

Cambiaría `MAX_UNIDADES` en `services.py`. El campo de cantidad del formulario usa esa constante y la API reutiliza `validar_cantidad`. Revisaría también los mensajes y las pruebas que fijan el límite de cinco. En la web y la API probaría que seis unidades se aceptan con stock suficiente, que siete se rechazan y que un juego con solo cinco unidades conserva su stock si pido seis.

### 4.2. Si pidieran filtrar el catálogo por edad mínima, ¿dónde lo harías?

Agregaría un parámetro entero opcional a `FiltrosJuegoSerializer`. Si el objetivo fuera encontrar juegos para una persona de diez años, `ListaJuegos.get_queryset` seleccionaría juegos cuya edad mínima fuera menor o igual a diez. Conservaría el filtro de visibilidad y probaría valores válidos, negativos y combinados con categoría y búsqueda en `test_api_publica.py`. El modelo ya tiene el campo.

### 4.3. ¿Cómo mostrarías el total formateado en pesos en la respuesta de pedidos?

Agregaría un campo de solo lectura en `PedidoSerializer`, calculado con `formatear_clp` sobre `Pedido.total`. Mantendría el total numérico para las aplicaciones que hacen cálculos. Probaría en `test_api_pedidos.py` que cambiar el precio del catálogo conserve ambos valores históricos. En `test_api_crear_pedido.py` verificaría que el cliente siga sin poder enviar un total propio.

### 4.4. ¿Cómo incorporarías un filtro por juego en Mis pedidos?

En `mis_pedidos_view` partiría de los pedidos del usuario autenticado y sobre esa consulta aplicaría el identificador del juego elegido. Agregaría el selector a `mis_pedidos.html`. Para probarlo, prepararía dos personas con compras del mismo juego y cambiaría el parámetro desde la dirección. En `test_historial.py` comprobaría que cada cuenta solo vea sus compras y se conserve el orden por fecha.

<a id="mapa"></a>
## 5. Mapa de archivos y pruebas para estudiar

Usa las referencias después de responder. Elige una prueba y predice qué debería ocurrir antes de leerla. Si tu predicción falla, vuelve al paso de la compra que explica la diferencia.

| Tema | Dónde se implementa | Qué revisar |
| --- | --- | --- |
| Registro y correo | [Formularios](../Juegomania/forms.py), [registro de la cuenta](../Juegomania/views.py) e [índice único](../Juegomania/migrations/0002_correo_unico.py) | [RegistroTests](../Juegomania/test_registro.py) comprueba el hash, el registro sin privilegios y el conflicto entre validación y guardado. |
| Sesión y cookies | [Rutas web](../Juegomania/urls.py), [InicioSesionView](../Juegomania/views.py) y [menú](../Juegomania/templates/Juegomania/base.html) | [SesionTests](../Juegomania/test_sesiones.py) cubre ingreso, salida, CSRF y retorno seguro al juego. |
| MVT y compra web | [Catálogo](../Juegomania/templates/Juegomania/catalogo.html), [detalle](../Juegomania/templates/Juegomania/detalle_juego.html) y [vistas](../Juegomania/views.py) | [CatalogoTests y PedidoTests](../Juegomania/tests.py) ejercitan filtros, compra anónima, CSRF, cantidad y stock. |
| Cuenta y precio | [Modelos](../Juegomania/models.py), [migración 0003](../Juegomania/migrations/0003_cuenta_y_precio_pedido.py) y [formato CLP](../Juegomania/formatos.py) | [PedidoTests](../Juegomania/tests.py) comprueba los datos históricos y la protección del usuario y el juego. |
| Transacciones | [crear_pedido y _descontar_stock](../Juegomania/services.py) | [ServicioPedidosTests](../Juegomania/test_servicios.py) valida las entradas. [CrearPedidoAPITests](../Juegomania/test_api_crear_pedido.py) simula el fallo de inserción. [probar_compras](../pruebas/stock_concurrente.py) enfrenta dos compras simultáneas en SQLite temporal. |
| Privacidad | [Mis pedidos](../Juegomania/templates/Juegomania/mis_pedidos.html), [comprobante](../Juegomania/templates/Juegomania/comprobante.html) y [PedidosPropios](../Juegomania/api/views.py) | [Historial web](../Juegomania/test_historial.py) y [lectura por API](../Juegomania/test_api_pedidos.py) prueban el aislamiento de las cuentas incluso para personal. |
| API pública y ORM | [Rutas de la API](../Juegomania/api/urls.py), [vistas genéricas](../Juegomania/api/views.py) y [serializers](../Juegomania/api/serializers.py) | [JuegosAPITests](../Juegomania/test_api_publica.py) verifica la consulta única, los filtros y las imágenes. [MetodosAPITests](../Juegomania/test_api_metodos.py) revisa el estado 405. |
| JWT y permisos | [REST_FRAMEWORK y SIMPLE_JWT](../config/settings.py) y [DetalleJuego](../Juegomania/api/views.py) | [AutenticacionJWTTests](../Juegomania/test_jwt.py) verifica firma y duración. [ActualizacionJuegosAPITests](../Juegomania/test_api_staff.py) prueba quién puede modificar cada campo. |
| Bodega y datos de prueba | [PedidoAdmin](../Juegomania/admin.py) y [seed_demo](../Juegomania/management/commands/seed_demo.py) | [PanelTests](../Juegomania/test_admin.py) cubre permisos, imágenes y compras. [Pruebas de carga](../Juegomania/test_seed_demo.py) comprueban que repetir el comando conserve las compras. |
| Publicación | [Ajustes](../config/settings.py), [entrada WSGI](../config/wsgi.py), [rutas](../config/urls.py) y [guía de despliegue](DESPLIEGUE.md) | [EnvironmentTests](../config/test_settings.py) verifica ajustes de entorno, HTTPS y directorios persistentes. [EstructuraProyectoTests](../config/test_estructura.py) comprueba la raíz del proyecto. La verificación del servidor requiere probar el sitio publicado. |

Para ensayar antes de la revisión, desde la carpeta de `manage.py` con el entorno virtual activo, ejecuta `python manage.py test`. La prueba de concurrencia se ejecuta aparte con `python -m pruebas.stock_concurrente`. En cada ronda debe haber una venta, un rechazo y cero unidades restantes. Explica por qué se espera ese resultado tanto entre dos navegadores como entre la web y la API.
