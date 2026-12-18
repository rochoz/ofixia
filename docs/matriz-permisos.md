# Matriz de permisos endpoint x rol (tarea 5.4)

- **Responsable:** Michel Garay
- **Colaboradora:** Constanza Mondadori (pruebas de 5.3)
- **Fecha:** mié 16/12/2026
- **Fuente:** `docs/contratos-seguridad.md` y contratos de cada módulo en `docs/contratos-modulos.md`

La matriz se prueba en `tests/test_matriz_permisos.py`. Los tests de cada módulo
(`tests/routers/`, `tests/test_solicitudes.py`, `tests/test_auth.py`) cubren
además los casos de exito y validaciones propios de su módulo.

## Endpoints públicos

| Endpoint | Sin token | Notas |
| --- | --- | --- |
| `POST /registro` | 201 | Solo permite `cliente` o `profesional`; `administrador` responde 422 |
| `POST /login` | 200 / 401 | 401 con credenciales inválidas; 403 si la cuenta está inactiva |
| `GET /health` | 200 | Sin autenticación |

## Matriz endpoint x rol

| Endpoint | `cliente` | `profesional` | `administrador` | Sin token | Errores de recurso o propiedad |
| --- | --- | --- | --- | --- | --- |
| `GET /categorias` | 200 | 200 | 200 | 401 | — |
| `POST /categorias` | 403 | 403 | 201 | 401 | 409 nombre duplicado; 422 payload inválido |
| `PATCH /categorias/{id}` | 403 | 403 | 200 | 401 | 404 inexistente; 409 nombre duplicado; 422 payload inválido |
| `POST /perfiles` | 403 | 201 | 403 | 401 | 409 perfil duplicado; 422 payload inválido |
| `POST /servicios` | 403 | 201 | 403 | 401 | 404 perfil o categoría inexistente; 409 categoría inactiva |
| `PATCH /servicios/{id}` | 403 | 200 | 403 | 401 | 404 inexistente o ajeno (ocultamiento); 409 categoría inactiva |
| `POST /solicitudes` | 201 | 403 | 403 | 401 | 404 servicio inexistente o inactivo |
| `GET /solicitudes` | 200 (propias) | 200 (recibidas) | 403 | 401 | — |
| `GET /solicitudes/{id}` | 200 (propia) | 200 (recibida) | 403 | 401 | 404 ajena o inexistente (ocultamiento) |
| `PATCH /solicitudes/{id}/presupuesto` | 403 | 200 (dueño) | 403 | 401 | 404 ajena o inexistente (ocultamiento); 409 solicitud no pendiente; 422 payload inválido |

Los 403 responden `{"detail": "No tenés permisos para esta acción"}`. Los 401
responden con el header `WWW-Authenticate: Bearer`.

## Pruebas

`tests/test_matriz_permisos.py` recorre los diez endpoints protegidos con los
tres roles:

| Prueba | Que verifica | Casos |
| --- | --- | --- |
| `test_sin_token_responde_401` | 401 y header `WWW-Authenticate` sin token | 10 |
| `test_rol_no_permitido_responde_403` | 403 con cada rol sin permiso | 16 |
| `test_rol_permitido_accede` | Respuesta de exito y campos relevantes | 14 |
| `test_recurso_inexistente_o_ajeno_responde_404` | 404 por recurso inexistente, inactivo o ajeno | 11 |

Total: 51 casos en verde.

En los casos de exito se comprueban campos de la respuesta o del recurso
creado (por ejemplo `nombre`, `activa`, `estado`, `cliente_id`,
`servicio_id`). `GET /categorias` se prueba con los tres roles; `GET
/solicitudes` y `GET /solicitudes/{id}` con `cliente` y `profesional`; y
`PATCH /solicitudes/{id}/presupuesto` con el profesional dueño.

Los casos 404 cubren: categoría inexistente en `PATCH /categorias/{id}`;
categoría inexistente en `POST /servicios`; servicio inexistente y servicio
ajeno en `PATCH /servicios/{id}`; servicio inexistente e inactivo en
`POST /solicitudes`; solicitud inexistente y solicitudes ajenas en `GET
/solicitudes/{id}`; y solicitud inexistente o ajena en `PATCH
/solicitudes/{id}/presupuesto`.
