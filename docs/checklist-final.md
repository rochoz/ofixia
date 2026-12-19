# Checklist final de entrega — Roadmap §10

## Identificación

- **Tarea:** 6.4 — Checklist final (etapa 6). Consolida Ezequiel Prestes; cada integrante verifica su módulo.
- **Fecha de la verificación:** 18/12/2026 y 19/12/2026 (repetición tras el merge de `main`).
- **SHA verificado:** `a09e6a7ee91726b53ed3c6f30f902e61a7ce3251` (rama `docs/checklist-final-6.4` con `main` mergeado; verificación inicial del 18/12 sobre `844e062a623a02a60b4ea7f7ffe2e82b529c4952`).
- **Entorno:** Windows, Python 3.12.6 (`py -3.12`, entorno aislado en `%TEMP%`), Ruff 0.11.2, Docker 29.10.1, Docker Compose v5.8.1, PostgreSQL 16 (`postgres:16-alpine`).
- **Fuente del checklist:** [Roadmap MVP v3.0](../Roadmap_MVP_Ofixia.docx) §10.1, §10.2 y §10.3. Los criterios se transcriben literalmente; no se incorporan criterios nuevos ni se duplica la [matriz de permisos](matriz-permisos.md).
- **Requisitos:** [SRS](../SRS_Grupo1_Ofixia%20%281%29.pdf) §§3, 4 y 7.
- **Dependencia:** la tarea 6.1 (cierre de hallazgos) sigue **PENDIENTE**. Los estados de este checklist son provisorios y deben reconfirmarse tras su cierre y sobre la versión final de `main`.

### Tipos de evidencia

- **Escrita:** lectura de código, contratos o documentación del repositorio.
- **Ejecución:** comando ejecutado durante esta consolidación; el resultado real se cita en «Ejecuciones realizadas».
- **Ajena:** evidencia producida por otra tarea o integrante; se identifica su origen y no se reprodujo aquí.

Evidencia transversal: desde el merge del 19/12 la suite incluye [`tests/test_e2e_flujo.py`](../tests/test_e2e_flujo.py) (tarea 5.2), que recorre de punta a punta con **JWT reales** —sin `client_as`— registro, login, perfil (creación y edición), servicio, búsqueda, solicitud, presupuesto, aceptación, finalización, valoración y consulta de valoraciones, con cliente, profesional y administrador; cubre RF-01 a RF-09 y los QA-02, QA-03 y QA-06.

## Ejecuciones realizadas (18/12/2026 y 19/12/2026)

Verificación inicial del 18/12 sobre `844e062` y **repetición completa del 19/12/2026 sobre `a09e6a7`** (tras el merge de `main` con la prueba E2E 5.2, la actualización de contratos, matriz y README, y el cambio de `app/schemas/valoraciones.py`): todos los comandos se repitieron con los **mismos resultados** (Ruff sin errores, `alembic heads`/`alembic check` sin novedad, `up -d --build` con base + migración + API, `401`/`429`/`422` en vivo y seis entidades en la base), salvo pytest que pasó de 543 a **546 pruebas**.

| # | Comando | Resultado real |
|---|---|---|
| 1 | `python -m ruff check .` (Ruff 0.11.2, Python 3.12.6) | `All checks passed!` |
| 2 | `python -m pytest -q` (Python 3.12.6, `TEST_DATABASE_URL` en `127.0.0.1:5434`, mismas variables que el CI) | 18/12: `543 passed, 1 warning in 50.54s`. 19/12 sobre `a09e6a7`: `546 passed, 1 warning in 25.36s` |
| 3 | `alembic heads` | `20261212_01 (head)` — una sola cabeza |
| 4 | `alembic check` (base de testing) | `No new upgrade operations detected.` |
| 5 | `alembic upgrade head` sobre base **vacía** en contenedor descartable (puerto 5599, sin volúmenes del proyecto) | `Running upgrade -> 20261212_01` y `alembic check` limpio después (18/12; sin cambios en `alembic/`, `app/models/` ni `app/db/` desde entonces, por lo que la evidencia vale para `a09e6a7`) |
| 6 | `docker compose config --quiet` | Sin errores de configuración |
| 7 | `docker compose up -d --build` | `db` healthy → `migrate` exit 0 → `api` arriba (repetido el 19/12 con reconstrucción de imágenes) |
| 8 | `docker compose ps` | `ofixia-db-1` (healthy) y `ofixia-api-1` (Up) |
| 9 | `GET /openapi.json` | `200`; 19 rutas publicadas (RF-01 a RF-10) |
| 10 | `GET /servicios` sin token | `401` con cabecera `WWW-Authenticate: Bearer` |
| 11 | `POST /login` inválido ×6 | intentos 1–5 → `401`; intento 6 → `429` |
| 12 | `POST /registro` con `rol: "administrador"` | `422` (`literal_error` en `rol`) |
| 13 | `psql` sobre la base de desarrollo | 1 usuario: `administrador`, `activo`, hash `$2b$12$…`; 4 categorías sembradas |
| 14 | `psql` (`pg_tables`) | Seis entidades: `usuarios`, `perfiles_profesionales`, `categorias`, `servicios`, `solicitudes`, `valoraciones` (+ `alembic_version`) |

**Incidencia registrada (19/12):** la primera corrida de pytest del día falló con `ConnectionTimeout` en 400 pruebas porque el contenedor de testing `ofixia-test-db-test-1` salió (exit 255) durante la reconstrucción de imágenes; 146 pruebas habían pasado antes de la caída. Se restableció el contenedor (conservando su volumen) y se repitió la suite completa: `546 passed`. La falla fue de infraestructura local, no del código.

No se ejecutó `docker compose down -v` (puede eliminar datos; corresponde a la tarea 6.5) ni se verificó el flujo desde un clon limpio o en otra computadora (tarea 6.2).

## §10.1 Requisitos no funcionales (SRS, sección 3)

| Código | Condición del SRS | Cómo verificarlo (oficial) | Pendiente | En progreso | Completado | Evidencia |
|---|---|---|---|---|---|---|
| RNF-01 | PostgreSQL como base de datos, corriendo en Docker. | `docker compose ps` muestra la base activa; la API usa ese contenedor y no una instalación local. | | | ✔ | Ejecución 7–8: `db` healthy y `api` arriba; `docker-compose.yml` fija `DATABASE_URL` con host `db`. |
| RNF-02 | Modelos con SQLAlchemy y migraciones versionadas en Alembic (nunca `create_all()`). | `create_all()` no aparece en el código; `alembic upgrade head` crea el esquema en una base vacía. | | | ✔ | Escrita + ejecución 3–5: sin `create_all()` en `app/` ni `alembic/`; upgrade desde base vacía y `check` limpio. |
| RNF-03 | Al menos un rol con permisos distintos a otro (el SRS define tres). | Un mismo endpoint responde 403 al rol sin permiso y éxito al autorizado. | | | ✔ | Ejecución 2: suite completa en verde, incluidos los 91 casos parametrizados de [`tests/test_matriz_permisos.py`](../tests/test_matriz_permisos.py) (19 endpoints protegidos con los tres roles) y los casos 403/200 de [`tests/routers/`](../tests/routers/). |
| RNF-04 | Contraseñas hasheadas (bcrypt) y JWT para las rutas protegidas. | Hash bcrypt en la base; las rutas protegidas responden 401 sin token válido. | | | ✔ | Ejecución 10 y 13: `401` + `WWW-Authenticate: Bearer`; hash `$2b$12$` en la base. [`tests/test_security.py`](../tests/test_security.py) cubre token vencido (`401`). |
| RNF-05 | Rate limiting en `/login` y `/registro`. | Al superar el límite configurado, ambos endpoints responden 429. | | | ✔ | Ejecución 11: 6.º login → `429`. [`tests/test_auth.py`](../tests/test_auth.py) cubre `429` en login y registro. |
| RNF-06 | Variables de entorno leídas con Pydantic Settings, nunca hardcodeadas. | Toda la configuración sale del entorno; `.env.example` versionado y sin secretos reales. | | | ✔ | Escrita: [`app/core/config.py`](../app/core/config.py) usa `pydantic-settings`; [`.env.example`](../.env.example) con valores de ejemplo (`SECRET_KEY=replace-with-a-random-local-value`, `ADMIN_PASSWORD_HASH=` vacío). |
| RNF-07 | `ruff check .` sin errores sobre todo el código del proyecto. | El comando termina sin errores sobre el repositorio completo, incluidas las pruebas. | | | ✔ | Ejecución 1: `All checks passed!` sobre `844e062` (18/12) y sobre `a09e6a7` (19/12). |
| RNF-08 | `docker compose up -d --build` levanta todo el stack (base + migración + API) con un solo comando. | Desde un clon limpio, un solo comando deja base, migraciones y API funcionando. | | ✔ | | Ejecución 7: un solo comando dejó base, migración y API operativas en este equipo. **Pendiente:** la condición «desde un clon limpio» se verifica en la tarea 6.2 / QA-09 (Magali). |

## §10.2 Requisitos funcionales (SRS, sección 4)

| Código | Requisito del SRS | Cómo verificarlo (oficial) | Pendiente | En progreso | Completado | Evidencia |
|---|---|---|---|---|---|---|
| RF-01 | Registro como cliente o profesional e inicio de sesión. | Ambos registros funcionan; registrar administrador se rechaza; el login devuelve un JWT; el administrador existe por migración. | | | ✔ | Ejecución 12 (`422` con `rol: administrador`) y 13 (administrador por migración); [`tests/test_flujo_auth.py`](../tests/test_flujo_auth.py) recorre registro → login → JWT real; [`tests/test_auth.py`](../tests/test_auth.py). |
| RF-02 | El administrador crea, edita y desactiva categorías. | Funciona para el administrador; cliente y profesional reciben 403. | | | ✔ | Ejecución 2: [`tests/routers/test_categorias.py`](../tests/routers/test_categorias.py) (17 pruebas) y [`tests/services/test_categorias.py`](../tests/services/test_categorias.py). |
| RF-03 | El profesional crea y edita su perfil. | Crea y edita presentación, localidad y contacto; no puede editar el de otro. | | | ✔ | Ejecución 2: [`tests/routers/test_perfiles.py`](../tests/routers/test_perfiles.py) (23 pruebas), incluida edición (`PATCH /perfiles/{perfil_id}`) y `404` por perfil ajeno. |
| RF-04 | El profesional publica, edita y desactiva sus servicios, cada uno en una categoría. | Funciona con categoría válida; no puede modificar servicios ajenos. | | | ✔ | Ejecución 2: [`tests/routers/test_servicios.py`](../tests/routers/test_servicios.py) (30) y [`tests/services/test_servicios.py`](../tests/services/test_servicios.py) (17). |
| RF-05 | Búsqueda de servicios por categoría y localidad, y valoraciones del profesional. | Los filtros devuelven solo servicios activos; sin token responde 401. | | | ✔ | Ejecución 2 y 10: [`tests/routers/test_busqueda_servicios.py`](../tests/routers/test_busqueda_servicios.py) (12) y [`tests/routers/test_consulta_valoraciones.py`](../tests/routers/test_consulta_valoraciones.py) (10); `401` sin token en vivo. **Nota:** limitación conocida en [`docs/contratos-modulos.md`](contratos-modulos.md) (ningún endpoint publica el `perfil_id` de un profesional ajeno). |
| RF-06 | El cliente solicita presupuesto sobre un servicio activo. | Crea la solicitud en estado pendiente; sobre un servicio inactivo se rechaza. | | | ✔ | Ejecución 2: [`tests/test_solicitudes.py`](../tests/test_solicitudes.py) (bloque RF-06) y flujo real con JWT en [`tests/test_flujo_auth.py`](../tests/test_flujo_auth.py). |
| RF-07 | El profesional responde con un monto y, opcionalmente, una fecha de reunión. | Solo en solicitudes que recibió; pasa a presupuestada. | | | ✔ | Ejecución 2: [`tests/test_solicitudes.py`](../tests/test_solicitudes.py) (presupuesto, propiedad y `409` si no está pendiente). |
| RF-08 | El cliente acepta o rechaza el presupuesto; el profesional finaliza una solicitud aceptada. | Las transiciones válidas funcionan y el resto se rechaza. | | | ✔ | Ejecución 2: [`tests/test_solicitudes.py`](../tests/test_solicitudes.py) (aceptar/rechazar/finalizar, `409` en estados incompatibles y terminales). |
| RF-09 | El cliente valora (1 a 5 y comentario) una sola vez cada solicitud propia finalizada. | Una segunda valoración, o una sobre solicitud no finalizada o ajena, se rechaza. | | | ✔ | Ejecución 2: [`tests/test_valoraciones.py`](../tests/test_valoraciones.py) (15 pruebas: `404` ajena, `409` no finalizada y duplicada, `422` fuera de rango y `422` por comentario ausente, vacío o solo espacios). En `main` se resolvió la discrepancia de obligatoriedad del comentario a favor del SRS: `comentario` es obligatorio en `app/schemas/valoraciones.py`. |
| RF-10 | Cada cliente y profesional ve solo sus propias solicitudes. | Con dos usuarios por rol, ninguno ve las solicitudes del otro. | | | ✔ | Ejecución 2: [`tests/test_solicitudes_propias.py`](../tests/test_solicitudes_propias.py) (14 pruebas) con dos clientes y dos profesionales. |

## §10.3 Verificaciones de calidad y entrega

| Código | Verificación | Criterio y responsables | Pendiente | En progreso | Completado | Evidencia |
|---|---|---|---|---|---|---|
| QA-01 | Relaciones y migraciones | Las seis entidades y sus relaciones existen en la base; `alembic upgrade head` desde cero, `alembic check` sin cambios pendientes y una sola cabeza. Responsable: Santiago | | | ✔ | Ejecución 3–5 y 14: seis entidades en la base, upgrade desde base vacía, `check` limpio y una sola cabeza. |
| QA-02 | Autenticación y autorización | Registro, login, token inválido o vencido (401), rol incorrecto (403); el administrador no se registra por el formulario público. Responsable: Michel · Colabora: Constanza | | | ✔ | Ejecución 2, 10–12: `401`, `429` y `422` de rol administrador en vivo; [`tests/test_auth.py`](../tests/test_auth.py), [`tests/test_security.py`](../tests/test_security.py) (token vencido), [`tests/test_dependencies.py`](../tests/test_dependencies.py), [`tests/test_flujo_auth.py`](../tests/test_flujo_auth.py). |
| QA-03 | Propiedad de recursos | Un profesional no modifica perfiles ni servicios ajenos y solo responde solicitudes recibidas; un cliente solo acepta o rechaza las suyas. Responsable: Constanza · Colabora: Michel | | | ✔ | Ejecución 2: casos de `404` (ocultamiento) por recurso ajeno en [`tests/routers/test_servicios.py`](../tests/routers/test_servicios.py), [`tests/routers/test_perfiles.py`](../tests/routers/test_perfiles.py) y [`tests/test_solicitudes.py`](../tests/test_solicitudes.py). |
| QA-04 | Transiciones de estado | Cada transición válida funciona; las inválidas (por ejemplo, pendiente → finalizada) se rechazan. Responsables: Magali (pruebas) y Ezequiel (función) | | | ✔ | Ejecución 2: [`tests/test_transiciones.py`](../tests/test_transiciones.py) parametriza todas las transiciones permitidas e inválidas; `409` en [`tests/test_solicitudes.py`](../tests/test_solicitudes.py). |
| QA-05 | Restricciones de valoración | Solo sobre solicitud propia finalizada, una sola vez, puntaje de 1 a 5; un profesional no puede valorarse a sí mismo. Responsable: Magali · Colabora: Ezequiel | | | ✔ | Ejecución 2: [`tests/test_valoraciones.py`](../tests/test_valoraciones.py) cubre ajena (`404`), no finalizada y duplicada (`409`), rango (`422`) y profesional (`403`). |
| QA-06 | Visibilidad de solicitudes | Con dos clientes y dos profesionales, cada uno ve únicamente las suyas. Responsable: Michel · Colabora: Constanza | | | ✔ | Ejecución 2: [`tests/test_solicitudes_propias.py`](../tests/test_solicitudes_propias.py) crea dos clientes y dos profesionales y verifica el aislamiento. |
| QA-07 | Ejecución de Ruff | `ruff check .` sobre la versión final de main, sin errores. Responsables: todos (verificación global: Santiago) | | ✔ | | Ejecución 1: sin errores sobre `844e062` (18/12) y `a09e6a7` (19/12). **Pendiente:** repetir sobre la versión final de `main` después del cierre de 6.1 (tarea 6.5, Santiago). |
| QA-08 | Docker Compose desde cero | `docker compose down -v` y luego `docker compose up -d --build`, sin pasos manuales. Responsable: Santiago | | ✔ | | Ejecución 7: `up -d --build` sin pasos manuales. **Pendiente:** el ciclo `down -v` no se ejecutó (elimina volúmenes y datos); corresponde a la tarea 6.5 (Santiago). |
| QA-09 | Prueba en otra computadora | Clon limpio, Compose y flujo completo en una computadora distinta de las del grupo: n.º 1 (jue 10), n.º 2 (mié 16) y repetición (jue 17). Responsables: Constanza (n.º 1) y Magali (n.º 2 y repetición) | ✔ | | | **Pendiente:** no ejecutable desde esta sesión; depende de la tarea 6.2 (Magali, acompañante Constanza). No hay segundo informe de repetición. |
| QA-10 | README | Instrucciones de instalación y ejecución: requisitos, variables, comandos, usuario administrador de demo y pruebas; una sección por módulo. Responsable: Michel (ensambla) · Colaboran: Santiago (infraestructura) y todos | | | ✔ | Escrita: [`README.md`](../README.md) incluye requisitos, tabla de variables, comandos de Compose, generación del hash del administrador de demo, `pytest`/`ruff`, migraciones y secciones por módulo (Autenticación, Categorías, Perfiles — con `PATCH /perfiles/{perfil_id}` y consulta de valoraciones —, Servicios y búsqueda, Solicitudes y presupuestos, Valoraciones, **Usuarios** y Errores habituales). En `main` se retiraron las notas de operaciones pendientes. Confirmar conformidad de Michel al consolidar. |
| QA-11 | Repositorio accesible | Público o con acceso para el profesor, verificado desde otra cuenta. Responsable: Santiago | ✔ | | | **Pendiente:** no verificable desde esta sesión; requiere comprobar el acceso desde una cuenta distinta (Santiago). |
| QA-12 | Datos de demostración | El script, ejecutado sobre una base limpia, deja el sistema listo para el guion de la demo. Responsable: Constanza · Colabora: Ezequiel | ✔ | | | **Pendiente:** aún no existe el script en `scripts/`; corresponde a la tarea 6.3. |
| QA-13 | Ensayo de la demostración | Guion con los tres roles ensayado; cada integrante puede explicar el proyecto completo. Responsables: todos (guion: Magali) | ✔ | | | **Pendiente:** no realizado; corresponde a la tarea 6.6. |

## Resumen de estados

| Estado | Cantidad | Filas |
|---|---|---|
| Completado | 24 | RNF-01 a RNF-07, RF-01 a RF-10, QA-01 a QA-06, QA-10 |
| En progreso | 3 | RNF-08, QA-07, QA-08 |
| Pendiente | 4 | QA-09, QA-11, QA-12, QA-13 |
| **Total** | **31** | |

**El checklist no alcanza todavía el 100 %:** quedan 7 filas sin completar. La tarea 6.4 se mantiene PARCIAL hasta que se cierren los pendientes.

## Pendientes, motivos y responsables

| Fila | Motivo | Responsable / tarea |
|---|---|---|
| RNF-08 | Falta verificar «desde un clon limpio»; solo se probó `up -d --build` en este equipo. | 6.2 (Magali) |
| QA-07 | Debe repetirse `ruff check .` sobre la versión final de `main`, después del cierre de 6.1. | 6.5 (Santiago) |
| QA-08 | Falta el ciclo `down -v` + `up -d --build` en entorno descartable. | 6.5 (Santiago) |
| QA-09 | Prueba en otra computadora y su repetición sin informe. | 6.2 (Magali, acompañante Constanza) |
| QA-11 | Acceso al repositorio desde otra cuenta sin verificar. | Santiago |
| QA-12 | Script de datos de demostración inexistente. | 6.3 (Constanza, acompañante Ezequiel) |
| QA-13 | Ensayo de la demostración no realizado. | 6.6 (todos, modera Santiago) |
| Todas | 6.1 (cierre de hallazgos) sigue PENDIENTE: los estados deben reconfirmarse tras su cierre. | 6.1 (todos, coordina Santiago) |

## Limitaciones de la evidencia

- La mayoría de las pruebas de roles y propiedad simulan la identidad con `client_as` (override de `get_current_user`); el flujo con JWT reales está cubierto por [`tests/test_e2e_flujo.py`](../tests/test_e2e_flujo.py) (tarea 5.2, incorporada en `main` el 19/12), por [`tests/test_flujo_auth.py`](../tests/test_flujo_auth.py) y por las verificaciones en vivo 10–12.
- No se ejecutó `docker compose down -v`, no se probó desde un clon limpio ni en otra computadora, y no se verificó el acceso al repositorio desde otra cuenta.
- No se modificaron código, modelos, migraciones, contratos, `docs/matriz-permisos.md` ni `README.md` durante esta consolidación.
- Los resultados citados corresponden a los SHA `844e062a623a02a60b4ea7f7ffe2e82b529c4952` (18/12) y `a09e6a7ee91726b53ed3c6f30f902e61a7ce3251` (19/12) y al entorno declarado; cualquier integración posterior exige repetir las verificaciones.

## Referencias

- [Roadmap MVP v3.0](../Roadmap_MVP_Ofixia.docx) §10.1, §10.2, §10.3.
- [SRS](../SRS_Grupo1_Ofixia%20%281%29.pdf) §§3, 4 y 7.
- [Contratos entre módulos](contratos-modulos.md) y [contrato de seguridad](contratos-seguridad.md).
- [Matriz de permisos](matriz-permisos.md) (solo enlace; no se duplica).
- [Estado de etapa 5](tasks/etapa-5/estado-actual.md) y [estado de etapa 6](tasks/etapa-6/estado-actual.md).
- [AGENTS.md](../AGENTS.md).
