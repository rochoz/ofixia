# Guías de implementación de Ofixia

## Propósito y fuentes
Estas guías convierten tareas planificadas en pasos revisables; no sustituyen fuentes ni declaran tareas completadas. Autoridad: **SRS** (requisitos, reglas y alcance), **Roadmap MVP v3.0** (secuencia, responsables, acompañantes y fechas), **AGENTS.md** (convenciones técnicas) y estas guías. Ante discrepancias, comunicar y pausar la decisión; prevalece el SRS.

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
- [Plantilla de tarea](plantilla-tarea.md)
- [Etapa 3](etapa-3/3.1-reunion-arranque.md) (guías 3.1 a 3.14 en esta carpeta)
- [Etapa 4](etapa-4/README.md)

Fechas y orden oficiales permanecen en Roadmap v3.0.

