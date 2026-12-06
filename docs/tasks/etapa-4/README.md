# Etapa 4 — Autenticación real y flujo de contratación

**Período Roadmap v3.0:** lunes 14 y martes 15 de diciembre de 2026 (días 12–13). Fechas y secuencia precisas están en `Roadmap_MVP_Ofixia.docx`, sección 5.4; esta síntesis no reemplaza tareas 4.1–4.14.

## Propósito

Integrar autenticación real al regresar Michel y completar RF-01 a RF-10 en `main` con pruebas. H3 es auth real integrada; H4 cierra funcionalidades el martes 15 a las 18:00. El Roadmap no asigna tareas obligatorias al fin de semana 12–13. Tras H4 se priorizan correcciones; alcance y requisitos siguen sujetos al SRS.

## Responsabilidades

| Integrante | Trabajo previsto |
|---|---|
| Michel Garay | Login, JWT, `get_current_user`, `require_role`, rate limiting y listado/detalle de solicitudes propias; integración de autenticación. |
| Santiago Gimenez | Coordinación e infraestructura; RF-07 respuesta y RF-08 aceptar/rechazar/finalizar; integración H4. |
| Ezequiel Prestes | Desactivación de servicios, búsqueda por categoría/localidad, revisión de servicios y acompañamiento. |
| Constanza Mondadori | Edición de perfil propio, consulta de valoraciones, desactivación de usuarios y pruebas de permisos/reglas. |
| Magali Giubi | Completar solicitud de presupuesto, valoración y actividades de prueba/guion que el Roadmap asigna. |

Consultar tareas 4.1–4.14 para alcance por tarea, dependencias, fecha, acompañamiento y aceptación. Esta página no añade desglose.

## Dependencias de etapa 3

- Modelo/migración inicial congelados (3.4); coordinar cambios con Santiago.
- Routers base integrados en H2 (3.14): categorías, servicios, solicitud, perfil y registro.
- Contrato de seguridad (2.4), tests-first de autorización (3.7) y fixtures `client_as` (2.8). Al integrar auth real, quitar skips y correr los casos de contrato.
- Tabla aprobada, pruebas 3.8 y función 3.9 para estados.

Los tests con usuarios simulados y los que usan JWT real son resultados distintos y se reportan por separado.

## Funcionalidades planificadas

Autenticación/login y rate limiting; desactivación y búsqueda de servicios; edición de perfil y consulta de valoraciones; validación final del POST de solicitud; responder, aceptar/rechazar/finalizar solicitudes; valorar; listar/detallar solicitudes propias; desactivar usuarios. Los IDs RF y orden por responsable se detallan en el Roadmap, sección 5.4. Verificar todo contra SRS.

## Integración y cierre

Declarar H3 únicamente si autenticación real está integrada y el flujo corto con tokens reales pasa. Declarar H4 únicamente si PR pendientes están integrados y RF-01–RF-10 con pruebas pasan en `main`. Si existen errores, omisiones o dependencias pendientes, registrar estado; no presentar integración como completa. Roadmap v3.0, secciones 5.2–5.4, es la fuente de fechas/secuencia.
