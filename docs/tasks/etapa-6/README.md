# Etapa 6 — Validación final y ensayo de la demo

## Propósito y período

El Roadmap MVP v3.0, §5.4, sitúa la etapa el jueves 17/12/2026. Se corrigen defectos detectados en la prueba externa y la auditoría, se repite la prueba, se preparan datos y se ensaya la demostración. Solo se corrigen errores, sin incorporar funcionalidades nuevas.

## Condición de entrada

Revisar los resultados de 5.9, 5.3 y 5.4 para 6.1. El cierre H4 y las verificaciones de etapa 5 deben comprobarse con evidencia. La [revisión de etapa 4](../etapa-4/README.md) y el [estado de etapa 5](../etapa-5/estado-actual.md) registran antecedentes con sus SHA. Las dependencias específicas de cada tarea se conservan a continuación.

## Tareas

| Guía | Responsable | Acompañante | Fecha | Depende de |
|---|---|---|---|---|
| [6.1 Cierre de hallazgos](6.1-cierre-hallazgos.md) | Todos, Santiago coordina | — | Jue 17, mañana | 5.9, 5.3, 5.4 |
| [6.2 Repetición de prueba externa](6.2-prueba-otra-computadora.md) | Magali Giubi | Constanza Mondadori | Jue 17 | 6.1 |
| [6.3 Datos de demostración](6.3-datos-demostracion.md) | Constanza Mondadori | Ezequiel Prestes, plantilla del script | Jue 17, mañana | 5.8, 5.10 |
| [6.4 Checklist final](6.4-checklist-final.md) | Ezequiel Prestes consolida | Todos, cada uno su módulo | Jue 17 | 6.1 |
| [6.5 Infraestructura final](6.5-verificacion-infraestructura.md) | Santiago Gimenez | — | Jue 17, tarde | 6.1 |
| [6.6 Ensayo](6.6-ensayo-demostracion.md) | Todos, Santiago modera | — | Jue 17, tarde | 6.3, 5.10 |

## Secuencia y cierre

Cerrar hallazgos en 6.1 y luego repetir la prueba externa y verificar checklist e infraestructura según sus dependencias. Preparar 6.3 cuando estén disponibles 5.8 y 5.10. Ensayar 6.6 con los datos y el guion. Las tareas independientes pueden avanzar cuando cumplan sus entradas.

H6 exige checklist al 100 %, segunda prueba en otra computadora correcta y demostración ensayada. Consultar el [estado actual](estado-actual.md) para las limitaciones de la evidencia.

## Advertencias y fuentes

La prueba n.º 2 es 5.9 y 6.2 es su repetición. La columna de dependencias de 6.1 no incluye 5.6, aunque su auditoría puede aportar hallazgos. Los pendientes funcionales de etapas anteriores requieren coordinación y no amplían esta etapa. Compose desde cero puede eliminar datos si se usan volúmenes existentes.

Rigen el [SRS](../../../SRS_Grupo1_Ofixia%20%281%29.pdf), el [Roadmap](../../../Roadmap_MVP_Ofixia.docx) y [AGENTS.md](../../../AGENTS.md), en ese orden. Consultar el Roadmap §§5.4, 6.3 y 10 y las [guías de etapa 5](../etapa-5/README.md).
