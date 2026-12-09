# DER conceptual de Ofixia

## Decisiones representadas

- El diagrama contiene únicamente Usuario, PerfilProfesional, Categoria, Servicio, Solicitud y Valoracion.
- Los nombres `id_usuario`, `id_perfil`, `id_categoria`, `id_servicio`, `id_solicitud` e `id_valoracion` se identifican como propuestas de diseño para PK. No se fijan tipos físicos.
- Se muestran las seis FK solicitadas. `usuario_id` y `solicitud_id` son obligatorias y únicas en sus entidades; las demás son obligatorias. No se agrega `profesional_id` a Solicitud ni una FK de Servicio a Usuario.
- Se anotan `Usuario.email` y `Categoria.nombre` como UNIQUE, `Valoracion.puntaje` con CHECK conceptual de 1 a 5 y `Valoracion.solicitud_id` como UNIQUE.
- `monto_presupuesto` y `fecha_reunion` se marcan nullable y se documenta que ambos pueden ser NULL al crear una solicitud pendiente. El monto debe estar presente cuando el profesional responde con un presupuesto.
- Solicitud se representa como entidad asociativa con atributos propios.
- Las cardinalidades son estructurales y no describen permisos de roles.
- Los valores documentados de `Solicitud.estado` son `pendiente`, `presupuestada`, `aceptada`, `rechazada` y `finalizada`; se presentan como valores del atributo, no como entidades ni relaciones.

## Ambigüedades pendientes

- La participación mínima de Usuario en Usuario–PerfilProfesional no está determinada. El máximo es uno para ambos extremos; la FK obligatoria y única de PerfilProfesional hace que cada perfil corresponda exactamente a un usuario. El mínimo del lado Usuario queda explícitamente pendiente y no se fija como 0..1.
- Los tipos físicos de las seis PK requieren aprobación.
- Usar enteros autoincrementales queda como recomendación técnica pendiente de aprobación.
- La revisión de Michel sobre Usuario y roles no tiene evidencia registrada en los entregables; el criterio de aceptación de 2.1 queda pendiente y no se presume aprobado.
- El archivo `SRS_Grupo1_Ofixia (1).pdf`, sección 2.2, se extrajo y contrastó directamente. Los seis nombres de entidad y sus atributos coinciden con el DER. El SRS enumera los cinco valores de `Solicitud.estado`, incluidos en la nota del diagrama. El SRS no define nombres ni tipos de PK; lista `cliente_id` y `servicio_id` en Solicitud. Los demás nombres técnicos de FK se conservan como propuestas según la especificación corregida.
- El SVG se exporta desde esta fuente Mermaid con el renderizador Mermaid 12.4.1 y `htmlLabels` desactivado para conservar SVG XML válido; los saltos de línea usan etiquetas Markdown multilínea.

## Validación del entregable

- Entidades: 6.
- Relaciones: 6.
- PK explícitas: 6, todas identificadas como propuestas.
- FK: 6, conectadas a sus PK de destino.
- Nulabilidad, restricciones, estados y decisiones pendientes: anotadas en Mermaid y reflejadas en el SVG exportado.
- El SVG es XML válido y se abrió para inspección visual en Edge. Las etiquetas de Usuario–PerfilProfesional quedan fuera de las tarjetas y el conector permanece visible.
- El contraste directo con SRS §2.2 quedó realizado; la validación de Michel sigue pendiente por falta de evidencia.
- No se añadieron entidades, atributos o relaciones fuera de la especificación corregida y de la matriz de la tarea.
