# Etapa 2 — Fundaciones técnicas y contratos

**Período según Roadmap MVP v3.0:** sábado 5 a martes 8 de diciembre de 2026 (días 3 a 6). Fuente de secuencia, responsables y aceptación: `Roadmap_MVP_Ofixia.docx`, secciones 5.2–5.4.

## Propósito

Dejar en `main` la infraestructura, el modelo, la migración inicial, los contratos de seguridad y módulos, y los fixtures antes del arranque de módulos. La etapa se realiza mientras Michel está de viaje desde el lunes 7; sus validaciones de Usuario/roles y contratos deben completarse en las fechas previas indicadas por el Roadmap.

## Orden y dependencias

| Tarea | Responsable | Acompañante | Fecha | Dependencia Roadmap |
|---|---|---|---|---|
| [2.1 DER](2.1-der-entidades.md) | Santiago | Michel (valida Usuario y roles) | sáb 5 | 1.2 |
| [2.2 Infraestructura Docker](2.2-infraestructura-docker.md) | Santiago | — | sáb 5 | 1.3 |
| [2.3 Configuración SQLAlchemy/Alembic](2.3-configuracion-sqlalchemy-alembic.md) | Santiago | — | dom 6 | 2.2 |
| [2.4 Contrato de seguridad](2.4-contrato-seguridad.md) | Michel | Santiago (borrador/revisión) | sáb 5 y dom 6, antes del viaje | 2.1 |
| [2.5 Contrato de módulos](2.5-contrato-modulos.md) | Santiago | Michel (revisa autorización) | dom 6 | 2.1 |
| [2.6 Modelos SQLAlchemy](2.6-modelos-sqlalchemy.md) | Santiago | Michel (valida Usuario/roles dom 6) | dom 6 y lun 7 | 2.1, 2.3 |
| [2.7 Migración inicial](2.7-migracion-inicial.md) | Santiago | — | lun 7 y mar 8 | 2.6 |
| [2.8 Fixtures de testing](2.8-fixtures-testing.md) | Santiago | — | mar 8 | 2.4, 2.7 |
| [2.9 Issues de etapas posteriores](2.9-issues-etapas-posteriores.md) | Santiago | — | mar 8 | 2.5, 2.8 |

Las tareas sin dependencia pueden avanzar en paralelo. Si una dependencia no está lista, pausar solo la parte que depende de ella y reportar el bloqueo; no usar código de una rama todavía no integrada como interfaz estable.

## Criterio de término: H1

El Roadmap considera terminada la etapa en H1 (martes 8): `main` contiene infraestructura, modelo, migración, contratos y fixtures; Compose levanta desde cero; el paquete de seguridad de Michel fue entregado antes de su viaje. Cada resultado se verifica según su tarea; este índice no declara que H1 esté alcanzado.

## Fuentes y convenciones

Usar la [plantilla de tarea](../plantilla-tarea.md), el [índice general](../README.md), `AGENTS.md` y contratos de `docs/`. El SRS mantiene autoridad sobre reglas y alcance; el Roadmap fija planificación. Infraestructura, modelos y migraciones son archivos sensibles coordinados por Santiago. Las definiciones no fijadas quedan explícitamente pendientes y se resuelven antes de convertirse en contratos.
