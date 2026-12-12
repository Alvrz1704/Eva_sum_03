# Cafetería Fiores · Guía visual para React

Las cuatro referencias compartidas por el estudiante orientan el diseño de las próximas etapas. La implementación de React comienza en la etapa 10.

## Identidad visual

Usar títulos gruesos y redondeados en el catálogo y una tipografía sencilla para precios, formularios y tablas. Reservar las sombras suaves para separar las tarjetas del fondo.

| Color sugerido | Uso |
| --- | --- |
| Espresso `#492414` | Encabezado del catálogo y texto sobre fondos claros |
| Crema `#FFF8EF` | Fondo general y texto sobre espresso |
| Caramelo `#985020` | Botón de ingreso y bordes de las fotografías |
| Rosa arcilla `#F2E3DD` | Fondo del panel y navegación lateral |
| Burdeos `#702C36` | Acciones del carrito y categoría seleccionada |

## Pantallas

**Inicio de sesión.** Dividir una tarjeta blanca en dos columnas. A la izquierda, enmarcar una fotografía de la preparación del café con un contorno curvo de color caramelo y dibujos finos de ramas y granos. A la derecha, colocar la marca Fiores, los campos de usuario y contraseña y el botón «Ingresar». En móvil, reducir la fotografía a una franja para mantener el formulario a la vista.

**Catálogo del cliente.** Combinar una cabecera espresso con un título color crema y una cuadrícula de tarjetas en tonos cálidos. Dejar que la imagen recortada de cada producto sobresalga del borde superior de su tarjeta. Mantener la búsqueda y las categorías al alcance del pulgar en móvil. Destacar el precio en pesos chilenos y el botón «Agregar». Mostrar «Agotado» y desactivar la compra cuando falte stock.

**Carrito.** Organizar cada fila con miniatura, nombre, botones de cantidad, subtotal y acción de eliminar. Separar el resumen con una línea fina. Debajo del total estimado, incluir la hora de retiro, la observación opcional y un botón ancho de color burdeos para «Confirmar pedido».

**Panel del encargado.** Usar una barra lateral rosa arcilla con la sección activa resaltada y superficies blancas de esquinas redondeadas. Dar prioridad a los filtros, las filas de productos y los pedidos del día. En móvil, plegar el menú y presentar cada pedido como una tarjeta con estado y siguiente acción visibles.

## Revisión en móvil y escritorio

- Comprobar que a 360 px de ancho se lean precios y estados sin desplazar la página horizontalmente.
- Reservar al menos 44 × 44 px para los controles táctiles y dejar espacio entre cambiar la cantidad y eliminar.
- Recorrer cada pantalla con teclado y comprobar que el foco sea visible. Acompañar los colores de estado con texto.
- Usar imágenes locales autorizadas, describir las que aporten información y ocultar los adornos a los lectores de pantalla.
