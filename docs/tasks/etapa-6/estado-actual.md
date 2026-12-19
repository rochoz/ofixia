# Estado inicial — Etapa 6

## Base de revisión

Revisión del 18/12/2026 sobre `283d6413d1bba82beea9f1e2d333d05bcb213d9e`, rama `docs/etapa-6-markdown`, coincidente con main al revisar la base. La auditoría de base no acreditó ninguna tarea como completada. Crear estas guías conserva los estados iniciales.

## Evidencia y pendientes

| Tarea | Estado | Evidencia disponible | Evidencia faltante |
|---|---|---|---|
| 6.1 | PENDIENTE | Guías 5.3, 5.4 y estado de etapa 5 | Lista de hallazgos cerrada con correcciones o descartes justificados |
| 6.2 | PENDIENTE | Procedimiento 5.9 | Segundo informe de la repetición sobre versión corregida |
| 6.3 | PENDIENTE | Guion 5.10 y categorías iniciales en migración | Script y lista en scripts/ con ejecución satisfactoria sobre base limpia |
| 6.4 | PARCIAL | Checklist oficial, matriz de permisos y estado de etapa 5 | Consolidación de todas las filas RNF, RF y QA con evidencia vigente |
| 6.5 | PARCIAL | Migración versionada, Compose y configuración de CI | Registro de las verificaciones sobre la versión final |
| 6.6 | PENDIENTE | Guía 5.10 con recorrido preliminar | Ensayo realizado con datos preparados y participación acreditada |

## Pruebas y resultados

La inspección de base encontró código y pruebas escritas por módulo, incluidos permisos y transiciones. Su existencia no acredita una ejecución satisfactoria. No se ejecutaron pytest, Ruff, Alembic ni Compose durante esta revisión documental.

El [estado de etapa 5](../etapa-5/estado-actual.md) registra antecedentes en `d4e12ecfbf7945dbcbf057c8a4a65fc89e7393d5`. Allí Ruff pasó en el entorno local de esa revisión. Pytest falló durante la carga con Python 3.14.7 y ejecutó cero pruebas. La PR #23 declaró 465 pruebas satisfactorias, resultado no reproducido en aquella revisión. El proyecto requiere Python 3.12. Ninguno de estos resultados acredita la verificación final del SHA actual.

## Dependencias y bloqueos

- 6.1 depende de 5.9, 5.3 y 5.4. Faltan resultados completos y el cierre de hallazgos.
- 6.2, 6.4 y 6.5 dependen de 6.1.
- 6.3 depende de 5.8 y 5.10. 6.6 depende de 6.3 y 5.10.
- La revisión histórica `283d641` registró pendientes de edición de perfil, consulta de valoraciones y baja de usuarios. Las tres operaciones están implementadas y documentadas en los contratos vigentes. La evidencia de ejecución y el cierre de las tareas de etapa 6 requieren verificación.

## Contradicciones y ambigüedades

- 6.1 menciona auditoría, pero sus dependencias oficiales no incluyen 5.6.
- 5.9 es la prueba n.º 2. 6.2 pide repetirla y entregar un segundo informe.
- La tarea 6.3 de §5.4 remite al desglose guiado de §6.3 del Roadmap.
- La variante `ruff check ..` no coincide con la referencia del Roadmap, que indica `ruff check .`.
- Las rutas RF-08 y las operaciones antes pendientes figuran en los contratos y la matriz actuales. Revisar resultados de ejecución antes de cerrar las verificaciones.
- Los estados de etapas 4 y 5 corresponden a SHA anteriores. El cierre H4 y la evidencia de etapa 5 requieren confirmación antes de declarar H6.

## Fuentes y cierre

Consultar el [Roadmap](../../../Roadmap_MVP_Ofixia.docx) §§5.4, 6.3 y 10, el [SRS](../../../SRS_Grupo1_Ofixia%20%281%29.pdf), [AGENTS.md](../../../AGENTS.md) y el [estado de etapa 4](../etapa-4/README.md). H6 requiere checklist al 100 %, prueba externa repetida correctamente y demostración ensayada.
