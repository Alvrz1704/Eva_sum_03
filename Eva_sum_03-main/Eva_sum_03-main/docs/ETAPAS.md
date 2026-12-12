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

La compra con cuenta y la comprobación de propiedad de los pedidos se incorporan en las etapas 2 y 3.
