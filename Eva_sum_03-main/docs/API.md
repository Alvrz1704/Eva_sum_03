# Juego Manía · API JSON

Las consultas devuelven objetos o listas JSON sin paginación. Para enviar datos, indicar `Content-Type: application/json`. La web HTML usa su propia sesión y formularios con CSRF. La API identifica al usuario mediante un token de acceso, incluso si ya ha ingresado en la web o en el panel.

| Método y ruta | Acceso | Resultado |
| --- | --- | --- |
| `GET /api/categorias/` y `GET /api/categorias/<id>/` | Público | Identificador y nombre. |
| `GET /api/juegos/` y `GET /api/juegos/<id>/` | Público | Juegos disponibles, incluidos los agotados. Con un token de personal también se ven los ocultos. |
| `POST /api/token/` | Usuario y contraseña | Recibe `username` y `password`. Devuelve `access` por 30 minutos y `refresh` por 24 horas. |
| `POST /api/token/refresh/` | Token de renovación | Recibe `refresh`. Devuelve un nuevo `access`, aunque el anterior haya vencido. |
| `GET /api/pedidos/` y `GET /api/pedidos/<id>/` | JWT | Solo las compras del titular. El listado empieza por la más reciente. |
| `POST /api/pedidos/` | JWT | Crea un pedido, descuenta stock y devuelve el comprobante JSON con estado 201. |
| `PATCH /api/juegos/<id>/` | JWT de personal | Cambia únicamente uno o más de los campos `stock`, `precio` y `disponible`. |

## Cómo consultar y modificar datos

Para buscar sin distinguir mayúsculas se puede usar `/api/juegos/?buscar=catan`. El filtro `/api/juegos/?categoria=2` usa el identificador de la categoría. Se pueden combinar en `/api/juegos/?categoria=2&buscar=catan`. Una categoría mal formada devuelve 400. Una categoría válida sin coincidencias devuelve una lista vacía. La web HTML mantiene su parámetro `q`.

Tras obtener los tokens, enviar la cabecera `Authorization: Bearer <access>` en cada petición privada. Guardar ambos tokens en el cliente y mantenerlos fuera de capturas, URL y registros.

Ejemplo de compra con el identificador de un juego disponible

```json
{"juego": 1, "cantidad": 2, "telefono": "000000000"}
```

Solo se aceptan esos tres campos. La cantidad es un entero de 1 a 5. La tienda y la API usan la misma transacción para comprobar disponibilidad, descontar unidades y guardar la cuenta y el precio de compra. Los importes se expresan en pesos chilenos enteros.

Ejemplo de cambio parcial para personal

```json
{"precio": 24990, "disponible": true}
```

Precio y stock admiten enteros no negativos según el modelo original. La disponibilidad requiere un booleano JSON. El cambio parcial conserva los campos omitidos.

## Interpretar los errores

DRF comprueba primero la autenticación y los permisos. En una ruta privada, la ausencia de JWT o un token incorrecto da 401. Un cliente con JWT que intenta modificar un juego recibe 403. Un recurso inexistente, un juego oculto al cliente o un pedido ajeno devuelve 404. Los datos inválidos devuelven 400. Si falla la inserción por un conflicto de integridad, la compra revierte el descuento y devuelve 409.

Con acceso válido, un método no admitido devuelve 405. Ningún recurso admite DELETE. Las categorías y juegos se crean desde el panel. Los pedidos no admiten PUT ni PATCH. HEAD y OPTIONS están disponibles para las consultas que correspondan.
