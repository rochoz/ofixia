# Estado actual de la etapa 5

- **Commit de referencia:** `d4e12ecfbf7945dbcbf057c8a4a65fc89e7393d5` — `Merge pull request #23 from rochoz/feature/rf08-estados-solicitudes`. Se alcanzó desde `e37b2b284159a48c20f5c2b483f08e25f474b1f8` mediante `git fetch origin` y `git merge --ff-only origin/main` (PR #22 ya estaba incluida en ese base).
- **Rama de trabajo:** `docs/etapa-5-markdown`, creada desde ese `main` actualizado. No se reutilizó `docs/etapa-5` ni se crearon worktrees.
- **Baseline histórico:** las guías registran como referencia histórica `e303ce567bfdb0d18ca90c49bc41323ce448d98b`. Este documento describe el estado vigente en el commit de referencia.
- **Fecha de la revisión:** 18/12/2026.

## 1. Funcionalidades implementadas y evidencia

| Requisito | Operación verificada | Evidencia |
|---|---|---|
| RF-01 | `POST /registro` (solo `cliente` o `profesional`) y `POST /login` (JWT); administrador excluido del registro público | `app/routers/auth.py`, `app/schemas/auth.py`, `tests/test_auth.py`, matriz pública en `docs/matriz-permisos.md` |
| RF-02 | `POST /categorias` para crear y `PATCH /categorias/{categoria_id}` para editar o desactivar (`activa: false`), solo administrador. `GET /categorias` permite listar a cualquier usuario autenticado | `app/routers/categorias.py`, `app/schemas/categorias.py`, `app/services/categorias.py`, `tests/routers/test_categorias.py`, `docs/matriz-permisos.md` |
| Identidad administrativa | Usuario inicial creado por la migración alembic desde `ADMIN_EMAIL` y `ADMIN_PASSWORD_HASH` (`bcrypt`), no por registro público | `README.md` §«Configuración y ejecución», `alembic/versions/20261212_01_initial_schema_and_seed.py` |
| RF-03 (creación) | `POST /perfiles` para el profesional autenticado | `app/routers/perfiles.py`, `docs/matriz-permisos.md`, `tests/routers/test_perfiles.py` |
| RF-04 | Alta `POST /servicios`, edición `PATCH /servicios/{servicio_id}` y desactivación `PATCH /servicios/{servicio_id}/desactivar` (profesional dueño o administrador) | `app/routers/servicios.py`, `app/services/servicios.py`, `docs/matriz-permisos.md`, `tests/routers/test_servicios.py` |
| RF-05 (búsqueda) | `GET /servicios` con filtros opcionales `categoria_id` y `localidad`, solo servicios activos | `app/routers/servicios.py`, `docs/contratos-modulos.md` §«Contrato implementado: búsqueda de servicios», `tests/routers/test_busqueda_servicios.py` |
| RF-06 | `POST /solicitudes`, estado inicial `pendiente` | `app/routers/solicitudes.py`, `docs/contratos-modulos.md`, `tests/test_solicitudes.py` |
| RF-07 | `PATCH /solicitudes/{solicitud_id}/presupuesto`, propiedad del profesional y transición `pendiente → presupuestada` | `app/services/solicitudes.py`, `docs/contratos-modulos.md`, `tests/test_solicitudes.py` |
| **RF-08** | `PATCH /solicitudes/{solicitud_id}/aceptar` y `/rechazar` (cliente dueño); `PATCH /solicitudes/{solicitud_id}/finalizar` (profesional dueño del servicio). Sin body; `200`, `401`, `403`, `404` por ocultamiento y `409` por transición inválida | Ver detalle más abajo |
| RF-09 | `POST /solicitudes/{solicitud_id}/valoracion`, cliente dueño, solicitud finalizada, una sola vez | `app/routers/valoraciones.py`, `app/services/valoraciones.py`, `docs/matriz-permisos.md`, `tests/test_valoraciones.py` |
| RF-10 | `GET /solicitudes` y `GET /solicitudes/{solicitud_id}` para cliente/profesional según propiedad | `app/routers/solicitudes.py`, `app/services/solicitudes.py`, `tests/test_solicitudes_propias.py` |

### Verificación específica de RF-08 tras PR #23

- **Rutas y roles:** `app/routers/solicitudes.py` registra las tres rutas `PATCH` con `require_role("cliente")` para aceptar/rechazar y `require_role("profesional")` para finalizar; traduce `SolicitudNoEncontradaError` a `404` y `TransicionInvalidaError` a `409`.
- **Propiedad:** `app/services/solicitudes.py` resuelve la propiedad desde el usuario autenticado (`solicitud.cliente_id == usuario_id` para el cliente; `solicitud.servicio.perfil.usuario_id == usuario_id` para el profesional), no desde el body.
- **Transiciones:** `app/services/transiciones.py` define el conjunto cerrado `pendiente → presupuestada`, `presupuestada → aceptada`, `presupuestada → rechazada`, `aceptada → finalizada`. `_aplicar_transicion()` valida antes de mutar, usa `SELECT ... FOR UPDATE` sobre la fila de `Solicitud` y hace rollback ante `SQLAlchemyError`. `rechazada` y `finalizada` son terminales.
- **Contratos:** `docs/contratos-modulos.md` §«Contrato implementado: RF-08» y las dos filas RF-08 de `docs/contratos-seguridad.md` describen las mismas rutas, roles, propiedad y códigos.
- **Pruebas presentes:** `tests/test_solicitudes.py` contiene el bloque RF-08 (éxito, `401`, `403`, `404` para ajena/inexistente, `409` para estados incompatibles y terminales, body ignorado, persistencia y rollback). Están en el repositorio; **no fueron ejecutadas localmente en esta revisión** (ver §4).

## 2. Funcionalidades pendientes o sin ruta aprobada

- RF-03 **edición** de perfil profesional: `app/routers/perfiles.py` solo expone creación; la edición sigue pendiente.
- **Consulta de valoraciones de profesionales** (parte de RF-05): `docs/contratos-seguridad.md` la mantiene como *ruta pendiente*.
- **Desactivación de usuarios** (SRS §2.1): *ruta pendiente* en `docs/contratos-seguridad.md`.
- `docs/matriz-permisos.md` registra 13 endpoints protegidos y 63 casos, pero **no incluye aún las tres rutas de RF-08**. Ampliarla corresponde a su responsable; no se duplicó ni modificó aquí.
- `README.md` sigue sin secciones por módulo ni ejemplos de API por módulo, y su encabezado todavía se describe como «base técnica inicial» sin funcionalidades de negocio. Corregirlo requiere la aprobación de su responsable; este cambio no toca el README raíz.
- **Desfase contractual puntual:** `docs/contratos-seguridad.md` conserva referencias de *ruta pendiente* para RF-02 (operaciones de categorías), RF-03 (creación de perfil profesional) y RF-10 (consulta de solicitudes propias). Esas tres operaciones ya están **implementadas** en el código y **reflejadas** en `docs/matriz-permisos.md`, pero esa implementación no equivale a su contratación formal en el contrato publicado. Existe, por lo tanto, un desfase entre el contrato publicado y el estado actual de implementación. La sincronización contractual queda pendiente de coordinación con Michel; los contratos no se modifican en esta etapa.
- Hito **4.14** (cierre e integración de RF-01 a RF-10) no está acreditado documentalmente en el repositorio, aunque las funcionalidades individuales listadas en §1 sí están implementadas.
- **Operación administrativa dentro del recorrido E2E**: el origen de la identidad está documentado, pero qué acción ejecutará ese rol sigue pendiente de definición del líder técnico/equipo.

## 3. Funcionalidades no verificadas en esta incorporación

- Prueba E2E con tokens reales (5.2): `tests/test_e2e_flujo.py` no existe. Los overrides `client_as` de `tests/conftest.py` simulan identidades y **no sustituyen** la evidencia de JWT reales.
- `tests/test_reglas_negocio.py` (5.3) no existe.
- Guion manual ejecutado en `/docs` y probado por una persona distinta de su autora (5.10): sin registro de ejecución.
- Docker Compose desde cero (5.8) y prueba en otra computadora (5.9): no ejecutados; no hay evidencia local de `down -v` / `up -d --build` ni de clon limpio en otro equipo.
- Auditoría RNF-06 (5.6): no se realizó el escaneo de secretos; el documento conservado es el procedimiento, no un informe de ejecución.
- Cobertura de la matriz de permisos posterior a RF-08: no ejecutada aquí.

## 4. Estado de las pruebas

- **`python -m pytest -q`: FALLÓ ANTES DE EJECUTAR PRUEBAS.** La carga de `tests/conftest.py` terminó con `TypeError: descriptor '__getitem__' requires a 'typing.Union' object but received a 'tuple'` durante el mapeo declarativo de SQLAlchemy, usando **`Python 3.14.7` local**. El proyecto declara **`Python 3.12` como runtime**, por lo que esta ejecución **no permite concluir que la suite falle bajo el runtime soportado**. **Cero pruebas ejecutadas**; no se modificó código, dependencias ni entorno para intentar subsanarlo.
- **`python -m ruff check .`: `All checks passed!`**. El ejecutable `ruff` no está disponible como comando directo en el PATH de este entorno, por lo que se invocó el módulo equivalente.
- La descripción de la PR #23 en GitHub declara «Ruff: PASS» y «Pytest: 465 passed». Es **un resultado declarado por la PR**, no una ejecución reproducida en este entorno.
- `tests/test_matriz_permisos.py` y `docs/matriz-permisos.md` documentan 63 casos de matriz; no fueron ejecutados aquí.

## 5. Limitaciones de la evidencia

- El análisis se basa en lectura de código y contratos en `d4e12ec`, más los dos comandos citados en §4. No hay resultado de pytest por la incompatibilidad de entorno indicada.
- No se ejecutaron Docker/Compose, Swagger UI, flujos con tokens reales ni pruebas en otro equipo; por lo tanto ninguno de esos ítems se declara aprobado.
- Las guías 5.1, 5.3, 5.5, 5.6 y 5.9 se presentan como registro histórico/procedimental. Los originales de esas guías no están disponibles en el historial Git inspeccionado para comparar su contenido. No se pudo verificar su identidad con los originales.
- Para interpretar los estados históricos de 5.3 (§4 y §7) y 5.9 (§4), contrastar las referencias a operaciones pendientes con las funcionalidades y los pendientes del presente documento (§§1–2). En `d4e12ec`, la desactivación de servicios, RF-08 y RF-09 están implementados; la búsqueda RF-05 también está implementada y la consulta de valoraciones sigue pendiente.
- Esta incorporación es documental y no introduce endpoints, permisos, resultados de pruebas ni funcionalidades nuevas.
- No se modificaron `README.md` raíz, `docs/matriz-permisos.md`, `docs/contratos-modulos.md`, `docs/contratos-seguridad.md`, código de aplicación, modelos, migraciones ni configuración Docker.

## 6. Referencias

- **SRS:** `SRS_Grupo1_Ofixia (1).pdf`, §§2.1 (roles y permisos), 2.2 (entidades), 3 (RNF-06/07/08), 4 (RF-01–RF-10) y 7 (aceptación y README).
- **Roadmap MVP v3.0:** `Roadmap_MVP_Ofixia.docx`, §§4.5 (reglas de negocio), 5.4 (tareas 5.1–5.10), 8–10.
- **Convenciones:** `AGENTS.md`, §§4–5 (arquitectura y datos), 6–7 (permisos y estados), 9–12 (seguridad, entorno, Docker y pruebas), 14 (reglas para agentes).
- **Contratos:** `docs/contratos-modulos.md` (RF-05, RF-06, RF-07 y RF-08) y `docs/contratos-seguridad.md` (matriz de autenticación/autorización y filas RF-08).
- **Matriz de permisos:** `docs/matriz-permisos.md`.
- **Pruebas pertinentes:** `tests/test_solicitudes.py` (RF-06/07/08), `tests/test_matriz_permisos.py`, `tests/test_transiciones.py`, `tests/test_valoraciones.py`, `tests/test_solicitudes_propias.py`, `tests/routers/test_busqueda_servicios.py`, `tests/routers/test_servicios.py`, `tests/test_auth.py`.
- **Código:** `app/main.py`, `app/routers/`, `app/services/solicitudes.py`, `app/services/transiciones.py`, `app/services/servicios.py`, `app/services/valoraciones.py`, `alembic/versions/20261212_01_initial_schema_and_seed.py`.
