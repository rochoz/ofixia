# Guías de implementación de Ofixia

## Propósito y fuentes

Estas guías convierten las tareas planificadas en procedimientos revisables. No sustituyen los documentos de referencia ni declaran tareas completadas.

Cada documento tiene autoridad sobre un ámbito específico:

- **SRS:** define requisitos funcionales, reglas de negocio y alcance del sistema.
- **Roadmap MVP v3.0:** define etapas, secuencia, responsables, acompañantes, dependencias y fechas.
- **AGENTS.md:** define convenciones técnicas y reglas de trabajo del repositorio.
- **Guías de implementación:** explican cómo ejecutar las tareas sin modificar los requisitos ni la planificación.

Si se detecta una contradicción, debe informarse y detenerse la decisión afectada hasta resolverla consultando la fuente correspondiente.

Fuentes: [SRS](../../SRS_Grupo1_Ofixia%20%281%29.pdf), [Roadmap](../../Roadmap_MVP_Ofixia.docx), [AGENTS](../../AGENTS.md).

## Flujo de trabajo
1. Leer la guía y el requisito SRS; confirmar alcance, dependencias, responsable, acompañante y estado real del módulo.
2. Acordar dudas de contratos antes de modificar interfaces compartidas.
3. Trabajar en rama independiente, mantener el cambio acotado y avisar al dueño antes de tocar archivos compartidos.
4. Implementar criterios verificables y pruebas; ejecutar `pytest` y `ruff check .` según corresponda. Reportar solo comandos realmente ejecutados.
5. Abrir PR pequeño, enlazar la tarea, describir alcance, pruebas y resultados, decisiones, pendientes y solicitar revisión al responsable indicado.

Si una dependencia no está integrada, avanzar solo con trabajo independiente. Para tests-first, dejarlos omitidos con motivo visible cuando así lo indique la guía y comunicar el bloqueo; nunca etiquetarlos como aprobados. No acoplarse a código de ramas sin integrar.

## Avances, bloqueos y entrega
Informar qué se hizo, qué falta, resultado real de las verificaciones y cuál es el siguiente paso. Explicar el bloqueo, impacto y a quién se consulta. Para entregar, actualizar la rama con `main`, resolver conflictos, correr las verificaciones correspondientes, abrir PR y atender comentarios antes de pedir integración.

## Git y colaboración
Respetar `AGENTS.md`: no desarrollar directamente en `main`; ramas independientes; commits descriptivos; PR para integrar; revisar conflictos y ejecutar verificaciones antes de abrir PR; no sobrescribir trabajo ajeno. Nombres de rama, formato exacto de commits y plantilla de PR no están fijados aquí: seguir el acuerdo vigente del README o confirmarlo con Santiago, sin inventar una regla.

Coordinar cambios en `app/main.py`, `app/models/`, `app/db/`, `app/core/config.py`, `app/core/security.py`, `alembic/` y `docker-compose.yml` con sus responsables. Santiago coordina infraestructura/migraciones.

## Índice
- [Etapa 2 — Fundaciones](etapa-2/README.md): tareas [2.1](etapa-2/2.1-der-entidades.md), [2.2](etapa-2/2.2-infraestructura-docker.md), [2.3](etapa-2/2.3-configuracion-sqlalchemy-alembic.md), [2.4](etapa-2/2.4-contrato-seguridad.md), [2.5](etapa-2/2.5-contrato-modulos.md), [2.6](etapa-2/2.6-modelos-sqlalchemy.md), [2.7](etapa-2/2.7-migracion-inicial.md), [2.8](etapa-2/2.8-fixtures-testing.md), [2.9](etapa-2/2.9-issues-etapas-posteriores.md).
- [Etapa 3 — Arranque de módulos](etapa-3/3.1-reunion-arranque.md) (guías 3.1 a 3.14 en esta carpeta).
- [Etapa 4 — Implementación e integración](etapa-4/README.md); fechas y secuencia en Roadmap v3.0.
- [Etapa 5 — Integración de extremo a extremo y auditoría](etapa-5/README.md): guías [5.1](etapa-5/5.1-integracion-final.md) a [5.10](etapa-5/5.10-guion-demo.md) y [estado actual](etapa-5/estado-actual.md).

## Fuente de fechas y secuencia

El Roadmap v3.0 es la fuente de responsables, acompañantes, dependencias y cronograma; estas guías explican cómo ejecutar las tareas sin reemplazarlo.
