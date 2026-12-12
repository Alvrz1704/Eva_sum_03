# Bitácora de IA de Cafetería Fiores

Proyecto de Programación Back End TI3041, Evaluación Sumativa N.º 4. El objetivo es transformar Juego Manía en una cafetería con Django REST Framework y React, conservando el historial y verificando cada funcionalidad.

## 12 de diciembre de 2026 · Etapa 0 · Auditoría

**Herramienta utilizada** — OpenAI Codex.

**Solicitud** — Inspeccionar el proyecto y su historial, comprobar la compatibilidad de las dependencias y trabajar por etapas con autorización antes de avanzar.

**Trabajo realizado** — Se recuperaron 11 commits del proyecto original tras comparar sus 39 archivos con la copia local. Se abrió la rama local `fiores` desde `fcca847`. Se documentaron los riesgos de publicación, los modelos, las rutas, las versiones probadas y el comportamiento de los pedidos en la [auditoría inicial](docs/AUDITORIA_INICIAL.md).

**Decisión** — Se descartó crear un historial nuevo al comprobar que la copia coincidía con el original. Se mantuvieron intactos el código, las dependencias declaradas y la base local.

**Corrección del agente durante la auditoría** — En el primer ensayo del fallo de escritura, Codex desactivó la depuración en memoria sin permitir el host local. La petición se rechazó antes de llegar a la vista. Una comprobación de control dio HTTP 400 con la lista de hosts vacía y 200 con `localhost` permitido. Al corregir los ajustes solo en el ensayo y repetirlo, se alcanzó el fallo simulado y se comprobó que el stock quedaba descontado. Esta corrección afecta al ensayo, no al código de la aplicación.

**Evidencia** — Las 19 migraciones se aplicaron en memoria. El proyecto original tenía 0 pruebas automatizadas. Los ensayos reprodujeron dos defectos heredados, el descuento de stock sin pedido y el cambio del importe de un comprobante anterior. El control de despliegue falló. Los detalles están en el informe.

**Commit de la etapa** — `[IA] Documentar la auditoría inicial de Juego Manía para Cafetería Fiores`.

### Revisión del estudiante

se revisa la primera etapa observando los cambios implementados esten bien ejecutados 
