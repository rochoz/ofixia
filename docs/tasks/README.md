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
- [Etapa 4 — Autenticación real y flujo de contratación](etapa-4/README.md)
  - [4.1 Login y autenticación](etapa-4/4.1-login-autenticacion.md) — PARCIAL
  - [4.2 Limitación de intentos de login y registro](etapa-4/4.2-rate-limiting.md) — COMPLETADA
  - [4.3 Integración H3](etapa-4/4.3-integracion-auth-h3.md) — PARCIAL
  - [4.4 Desactivación de servicios](etapa-4/4.4-servicios-desactivacion.md) — COMPLETADA
  - [4.5 Edición de perfil](etapa-4/4.5-edicion-perfil.md) — PENDIENTE
  - [4.6 Consulta de valoraciones](etapa-4/4.6-consulta-valoraciones.md) — COMPLETADA
  - [4.7 Validación de solicitudes](etapa-4/4.7-validacion-solicitudes.md) — PARCIAL
  - [4.8 Respuesta de presupuesto](etapa-4/4.8-respuesta-presupuesto.md) — COMPLETADA
  - [4.9 Búsqueda de servicios](etapa-4/4.9-busqueda-servicios.md) — COMPLETADA
  - [4.10 Transiciones de solicitudes](etapa-4/4.10-transiciones-solicitudes.md) — COMPLETADA
  - [4.11 Valoración](etapa-4/4.11-valoracion.md) — PARCIAL
  - [4.12 Solicitudes propias](etapa-4/4.12-solicitudes-propias.md) — COMPLETADA
  - [4.13 Desactivación de usuarios](etapa-4/4.13-desactivacion-usuarios.md) — PENDIENTE
  - [4.14 Cierre H4](etapa-4/4.14-cierre-h4.md) — PARCIAL
- [Etapa 5 — Integración de extremo a extremo y auditoría](etapa-5/README.md): guías [5.1](etapa-5/5.1-integracion-final.md) a [5.10](etapa-5/5.10-guion-demo.md) y [estado actual](etapa-5/estado-actual.md).
- [Etapa 6 — Validación final y ensayo de la demo](etapa-6/README.md)
  - [6.1 Cierre de hallazgos](etapa-6/6.1-cierre-hallazgos.md) — PENDIENTE
  - [6.2 Repetición de prueba externa](etapa-6/6.2-prueba-otra-computadora.md) — PENDIENTE
  - [6.3 Datos de demostración](etapa-6/6.3-datos-demostracion.md) — PENDIENTE
  - [6.4 Checklist final](etapa-6/6.4-checklist-final.md) — PARCIAL
  - [6.5 Infraestructura final](etapa-6/6.5-verificacion-infraestructura.md) — PARCIAL
  - [6.6 Ensayo de demostración](etapa-6/6.6-ensayo-demostracion.md) — PENDIENTE
  - [Estado actual](etapa-6/estado-actual.md)
- [Etapa 7 — Entrega (sin desarrollo)](etapa-7/README.md)
  - [7.1 Verificación final](etapa-7/7.1-verificacion-final.md) — PENDIENTE de acreditar
  - [7.2 Repositorio final](etapa-7/7.2-repositorio-final.md) — PENDIENTE de acreditar
  - [7.3 Entrega y demostración](etapa-7/7.3-entrega-demostracion.md) — PENDIENTE de acreditar
  - [Estado actual](etapa-7/estado-actual.md)

## Fuente de fechas y secuencia

El Roadmap v3.0 es la fuente de responsables, acompañantes, dependencias y cronograma; estas guías explican cómo ejecutar las tareas sin reemplazarlo.
