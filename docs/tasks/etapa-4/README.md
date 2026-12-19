# Etapa 4 — Autenticación real y flujo de contratación

## Contexto

El Roadmap MVP v3.0, §§5.2–5.4, sitúa la etapa el lunes 14 y martes 15 de diciembre de 2026. El objetivo es integrar la autenticación real y completar RF-01 a RF-10 en `main` con pruebas. El SRS conserva autoridad sobre los requisitos.

## Responsabilidades y dependencias

La tabla conserva los responsables, acompañantes y dependencias de la tarea en el Roadmap §5.4. La integración H2 (3.14), el contrato de seguridad (2.4), las pruebas de autorización (3.7), las transiciones (3.8 y 3.9) y los fixtures (2.8) proporcionan contexto para esta etapa. Los cambios en modelos, migraciones y contratos compartidos requieren coordinación según AGENTS.md.

## Tareas

| Tarea | Alcance | Responsable / acompañante | Depende de | Estado de implementación |
|---|---|---|---|---|
| [4.1](4.1-login-autenticacion.md) | Login y autenticación | Michel Garay / Constanza Mondondori (reporta los fallos de sus pruebas 3.7) | 3.13, 3.7 | PARCIAL |
| [4.2](4.2-rate-limiting.md) | Limitación de intentos de login y registro | Michel Garay / Santiago Gimenez (revisa la configuración) | 3.13 | COMPLETADA |
| [4.3](4.3-integracion-auth-h3.md) | Integración H3 | Michel Garay / Santiago Gimenez | 4.1, 4.2 | PARCIAL |
| [4.4](4.4-servicios-desactivacion.md) | Desactivación de servicios | Ezequiel Prestes / Santiago Gimenez (revisión) | 3.10 | COMPLETADA |
| [4.5](4.5-edicion-perfil.md) | Edición de perfil | Constanza Mondondori / Ezequiel Prestes (acompaña) | 3.12 | PENDIENTE |
| [4.6](4.6-consulta-valoraciones.md) | Consulta de valoraciones | Constanza Mondondori / Ezequiel Prestes (acompaña) | 3.3, 3.12 | COMPLETADA |
| [4.7](4.7-validacion-solicitudes.md) | Validación de solicitudes | Magali Giubi / Ezequiel Prestes (revisión) | 3.11, 3.10 | PARCIAL |
| [4.8](4.8-respuesta-presupuesto.md) | Respuesta de presupuesto | Santiago Gimenez / Constanza Mondondori (pruebas de reglas en 5.3) | 3.9, 3.11 | COMPLETADA |
| [4.9](4.9-busqueda-servicios.md) | Búsqueda de servicios | Ezequiel Prestes / — | 3.10, 3.12 | COMPLETADA |
| [4.10](4.10-transiciones-solicitudes.md) | Transiciones de solicitudes | Santiago Gimenez / Constanza Mondondori (pruebas de reglas en 5.3) | 4.8 | COMPLETADA |
| [4.11](4.11-valoracion.md) | Valoración | Magali Giubi / Ezequiel Prestes (acompaña las validaciones) | 3.3, 3.9 | PARCIAL |
| [4.12](4.12-solicitudes-propias.md) | Solicitudes propias | Michel Garay / Constanza Mondondori (pruebas en 5.3) | 4.1, 3.11 | COMPLETADA |
| [4.13](4.13-desactivacion-usuarios.md) | Desactivación de usuarios | Constanza Mondondori / Michel Garay | 4.1 | PENDIENTE |
| [4.14](4.14-cierre-h4.md) | Cierre H4 | Santiago Gimenez / Todos | 4.1 a 4.13 | PARCIAL |

La clasificación se refiere al commit `77590ce61157e43235e993e64fefecbfca46a378`, excepto la tarea 4.6: se implementó después en la rama `tarea-4.6-consulta-valoraciones` (commit `aa6ef69`) y su fila ya refleja ese cambio. COMPLETADA indica que la implementación y las pruebas escritas respaldan el criterio funcional original cuando este no exige acreditar una ejecución satisfactoria. PARCIAL incluye criterios de ejecución o componentes sin acreditar. PENDIENTE indica que falta el entregable principal. No se ejecutó la suite en la revisión de `77590ce`; los resultados de 4.6 están registrados en su guía. La aprobación contractual se distingue de la implementación.

## Cierre H3 y H4

- H3 requiere autenticación real integrada, casos de 3.7 sin omisiones y flujo corto con tokens reales satisfactorio, con los módulos existentes en verde.
- H4 requiere integrar los PR pendientes y verificar RF-01 a RF-10 en `main` con todas las pruebas pasando. El Roadmap fija el cierre para el martes 15 a las 18:00. Desde allí se corrigen errores.

La documentación por sí sola no acredita H3 ni H4. H4 permanece sin acreditar. La edición de perfil y la desactivación de usuarios siguen pendientes en el código inspeccionado; la consulta de valoraciones (4.6) se implementó después, en el commit `aa6ef69`.

## Fuentes

[Roadmap §5.4](../../../Roadmap_MVP_Ofixia.docx), [SRS](../../../SRS_Grupo1_Ofixia%20%281%29.pdf), [AGENTS.md](../../../AGENTS.md), [contrato de seguridad](../../contratos-seguridad.md), [contratos de módulos](../../contratos-modulos.md) y [estado de Etapa 5](../etapa-5/estado-actual.md).
