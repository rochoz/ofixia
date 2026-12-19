# Estado de la etapa 5

## Base de revisión

Revisión documental sobre `668f8cb1957763cae5093cfbeb8ade348280ae35`. El registro anterior del 18/12/2026 corresponde a `d4e12ecfbf7945dbcbf057c8a4a65fc89e7393d5`. Sus bloqueos de edición de perfil, consulta de valoraciones y baja de usuarios reflejaban esa revisión.

## Operaciones disponibles

| Requisito | Operaciones y evidencia |
|---|---|
| RF-01 | POST /registro y /login. Registro público para cliente y profesional. app/routers/auth.py, tests/test_auth.py. |
| RF-02 | `POST /categorias` y `PATCH /categorias/{categoria_id}` para administrador, `GET /categorias` autenticado. app/routers/categorias.py, tests/routers/test_categorias.py. |
| RF-03 | POST /perfiles y PATCH /perfiles/{perfil_id} para profesional; edición propia, 404 ajeno o inexistente, 422 datos inválidos. app/services/perfiles.py, tests/routers/test_perfiles.py. |
| RF-04 | `POST /servicios` para profesional con perfil y `PATCH /servicios/{servicio_id}` para el propietario; PATCH /servicios/{id}/desactivar para dueño o administrador. 404 ajeno al profesional. app/services/servicios.py, tests/routers/test_servicios.py. |
| RF-05 | GET /servicios filtra servicios activos por categoría y localidad. GET /perfiles/{id}/valoraciones requiere autenticación, devuelve 404 si el perfil no existe. tests/routers/test_busqueda_servicios.py y test_consulta_valoraciones.py. |
| RF-06 y RF-07 | POST /solicitudes para cliente sobre servicio activo, PATCH /solicitudes/{id}/presupuesto para profesional dueño. tests/test_solicitudes.py. |
| RF-08 | PATCH /solicitudes/{id}/aceptar y /rechazar para cliente dueño, /finalizar para profesional dueño. 404 ajeno, 409 transición inválida. app/services/transiciones.py y solicitudes.py, tests/test_solicitudes.py. |
| RF-09 | POST /solicitudes/{id}/valoracion para cliente dueño, solicitud finalizada, una vez. 201, 404 ajena, 409 estado o duplicado, 422 datos inválidos. tests/test_valoraciones.py. |
| RF-10 | GET /solicitudes y /solicitudes/{id} para cliente o profesional según propiedad. tests/test_solicitudes_propias.py. |
| Baja administrativa | PATCH /usuarios/{id}/desactivar para administrador. 200 idempotente, 404 inexistente. tests/routers/test_usuarios.py. |

Los contratos vigentes figuran en docs/contratos-seguridad.md y docs/contratos-modulos.md. La matriz publicada y sus pruebas están en docs/matriz-permisos.md y tests/test_matriz_permisos.py.

## Evidencia y límites

Existe tests/test_e2e_flujo.py con registro, login y JWT reales de cliente, profesional y administrador. Incluye edición de perfil, consulta de valoraciones y desactivación de servicio por administrador. La cobertura escrita requiere ejecución para acreditar 5.2. Las pruebas por módulo y de matriz aportan cobertura de reglas, cuya consolidación corresponde a 5.3.

El registro histórico del 18/12/2026 sobre `d4e12ec` informó Ruff satisfactorio y fallo de carga de pytest con Python 3.14.7, con cero casos ejecutados. La PR #23 declaró 465 casos aprobados, resultado no reproducido en aquella revisión. La revisión de etapa 4 registra 546 pruebas aprobadas y Ruff satisfactorio en `9cbeceffa89a972fc0778a3c094f1107621a3bb3`. Estos resultados corresponden a sus respectivos SHA.

El [guion publicado](../../guion-demo.md) registra ejecución manual sobre `283d641` y queda pendiente la reproducción por otra persona. No acredita ejecución sobre la base actual.

## Pendientes de verificación

El cierre integral H4 y H5 requiere evidencia de aceptación. La existencia de pruebas y procedimientos no acredita su ejecución sobre esta versión. Quedan por acreditar la prueba externa, Compose desde cero, auditoría de configuración y las restantes verificaciones de cada tarea. H6 requiere su checklist y ensayo conforme al Roadmap.

## Fuentes

Consultar SRS, Roadmap §§4.5, 5.4 y 10, AGENTS.md, contratos publicados y pruebas indicadas. La revisión documental no ejecutó pruebas, migraciones ni contenedores.

## 4. Estado de las pruebas

### Antecedentes del 18/12/2026

Registro histórico sobre `d4e12ecfbf7945dbcbf057c8a4a65fc89e7393d5`. Los resultados corresponden a esa revisión y no acreditan una ejecución actual.

- **`python -m pytest -q`: FALLÓ ANTES DE EJECUTAR PRUEBAS.** La carga de `tests/conftest.py` terminó con `TypeError: descriptor '__getitem__' requires a 'typing.Union' object but received a 'tuple'` durante el mapeo declarativo de SQLAlchemy, usando **`Python 3.14.7` local**. El proyecto declara **`Python 3.12` como runtime**, por lo que esta ejecución **no permite concluir que la suite falle bajo el runtime soportado**. **Cero pruebas ejecutadas**; no se modificó código, dependencias ni entorno para intentar subsanarlo.
- **`python -m ruff check .`: `All checks passed!`**. El ejecutable `ruff` no está disponible como comando directo en el PATH de este entorno, por lo que se invocó el módulo equivalente.
- La descripción de la PR #23 en GitHub declara «Ruff: PASS» y «Pytest: 465 passed». Es **un resultado declarado por la PR**, no una ejecución reproducida en este entorno.
- `tests/test_matriz_permisos.py` y `docs/matriz-permisos.md` documentan 63 casos de matriz; no fueron ejecutados aquí.

### Evidencia histórica de RF-08

En `d4e12ecfbf7945dbcbf057c8a4a65fc89e7393d5`, PR #23, se registró la siguiente inspección estática.

- **Rutas y roles:** `app/routers/solicitudes.py` registra las tres rutas `PATCH` con `require_role("cliente")` para aceptar/rechazar y `require_role("profesional")` para finalizar; traduce `SolicitudNoEncontradaError` a `404` y `TransicionInvalidaError` a `409`.
- **Propiedad:** `app/services/solicitudes.py` resuelve la propiedad desde el usuario autenticado (`solicitud.cliente_id == usuario_id` para el cliente; `solicitud.servicio.perfil.usuario_id == usuario_id` para el profesional), no desde el body.
- **Transiciones:** `app/services/transiciones.py` define el conjunto cerrado `pendiente → presupuestada`, `presupuestada → aceptada`, `presupuestada → rechazada`, `aceptada → finalizada`. `_aplicar_transicion()` valida antes de mutar, usa `SELECT ... FOR UPDATE` sobre la fila de `Solicitud` y hace rollback ante `SQLAlchemyError`. `rechazada` y `finalizada` son terminales.
- **Contratos:** `docs/contratos-modulos.md` §«Contrato implementado: RF-08» y las dos filas RF-08 de `docs/contratos-seguridad.md` describen las mismas rutas, roles, propiedad y códigos.
- **Pruebas presentes:** `tests/test_solicitudes.py` contiene el bloque RF-08 (éxito, `401`, `403`, `404` para ajena/inexistente, `409` para estados incompatibles y terminales, body ignorado, persistencia y rollback). Están en el repositorio; **no fueron ejecutadas localmente en esta revisión** (ver §4).
