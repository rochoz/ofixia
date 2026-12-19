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
| `PATCH /perfiles/{perfil_id}` | 403 | 200 (propio) | 403 | 401 | 404 inexistente o ajeno (ocultamiento); 422 ID no numérico o payload inválido |
| `GET /perfiles/{id}/valoraciones` | 200 | 200 | 200 | 401 | 404 perfil inexistente; 422 `perfil_id` no numérico |
| `POST /servicios` | 403 | 201 | 403 | 401 | 404 perfil o categoría inexistente; 409 categoría inactiva |
| `PATCH /servicios/{id}` | 403 | 200 | 403 | 401 | 404 inexistente o ajeno (ocultamiento); 409 categoría inactiva |
| `PATCH /servicios/{id}/desactivar` | 403 | 200 (propio) | 200 (cualquiera) | 401 | 404 inexistente o ajeno al profesional (ocultamiento) |
| `GET /servicios` | 200 | 200 | 200 | 401 | 422 filtros inválidos; sin coincidencias: 200 con lista vacía |
| `POST /solicitudes` | 201 | 403 | 403 | 401 | 404 servicio inexistente o inactivo |
| `GET /solicitudes` | 200 (propias) | 200 (recibidas) | 403 | 401 | — |
| `GET /solicitudes/{id}` | 200 (propia) | 200 (recibida) | 403 | 401 | 404 ajena o inexistente (ocultamiento) |
| `PATCH /solicitudes/{id}/presupuesto` | 403 | 200 (dueño) | 403 | 401 | 404 ajena o inexistente (ocultamiento); 409 solicitud no pendiente; 422 payload inválido |
| `PATCH /solicitudes/{id}/aceptar` | 200 (propia) | 403 | 403 | 401 | 404 ajena o inexistente (ocultamiento); 409 solicitud no presupuestada |
| `PATCH /solicitudes/{id}/rechazar` | 200 (propia) | 403 | 403 | 401 | 404 ajena o inexistente (ocultamiento); 409 solicitud no presupuestada |
| `PATCH /solicitudes/{id}/finalizar` | 403 | 200 (dueño) | 403 | 401 | 404 ajena o inexistente (ocultamiento); 409 solicitud no aceptada |
| `POST /solicitudes/{id}/valoracion` | 201 (propia finalizada) | 403 | 403 | 401 | 404 ajena o inexistente (ocultamiento); 409 no finalizada o ya valorada; 422 payload inválido |
| `PATCH /usuarios/{id}/desactivar` | 403 | 403 | 200 | 401 | 404 inexistente; 200 si ya está inactivo (idempotente) |

Los 403 responden `{"detail": "No tenés permisos para esta acción"}`. Los 401
responden con el header `WWW-Authenticate: Bearer`.

En `PATCH /perfiles/{perfil_id}` se compara `usuario_id` del perfil con
el ID del usuario autenticado. Un perfil ajeno o inexistente responde
404 con `Perfil no encontrado`. La respuesta 200 contiene `id`, `nombre`,
`presentacion`, `localidad` y `telefono`. Se requiere al menos uno de
los cuatro campos editables. `nombre` no admite null ni texto vacío o
solo espacios. Los otros tres admiten null para limpiar el campo y rechazan
texto vacío o solo espacios. Se recortan los extremos del texto, los campos
omitidos conservan su valor y los campos adicionales se rechazan con 422.

## Pruebas

`tests/test_matriz_permisos.py` recorre dieciocho de los diecinueve endpoints
protegidos de la tabla con los tres roles. El PATCH de perfil se prueba por
separado en `tests/routers/test_perfiles.py` y no se incluye en estos conteos:

| Prueba | Que verifica | Casos |
| --- | --- | --- |
| `test_sin_token_responde_401` | 401 y header `WWW-Authenticate` sin token | 18 |
| `test_rol_no_permitido_responde_403` | 403 con cada rol sin permiso | 27 |
| `test_rol_permitido_accede` | Respuesta de exito y campos relevantes | 27 |
| `test_recurso_inexistente_o_ajeno_responde_404` | 404 por recurso inexistente, inactivo o ajeno | 19 |

Total de la suite parametrizada: 91 casos.

Para el PATCH de perfil, `tests/routers/test_perfiles.py` incluye
`test_editar_sin_autenticacion_devuelve_401`,
`test_editar_usuario_inactivo_devuelve_401`,
`test_rol_no_profesional_editar_devuelve_403` (cliente y administrador),
`test_profesional_edita_su_perfil_y_recibe_respuesta_publica`,
`test_editar_perfil_ajeno_devuelve_404_con_igual_detalle_que_inexistente` y
`test_payload_invalido_o_campos_adicionales_editar_devuelve_422`.
Las pruebas de rol, propiedad y validación usan una identidad simulada mediante
el fixture `client_as`; no verifican la firma ni el vencimiento de un JWT.
También se prueban la conservación de campos omitidos, el borrado con null
y el recorte de nombre. No se encontró una prueba específica del PATCH con
`perfil_id` no numérico, aunque la ruta lo valida como entero.

En los casos de exito se comprueban campos de la respuesta o del recurso
creado (por ejemplo `nombre`, `activa`, `estado`, `cliente_id`,
`servicio_id`). `GET /categorias` y `GET /perfiles/{id}/valoraciones` se
prueban con los tres roles; `GET
/solicitudes` y `GET /solicitudes/{id}` con `cliente` y `profesional`; y
`PATCH /solicitudes/{id}/presupuesto` con el profesional dueño; `GET
/servicios` con los tres roles autenticados; desactivación con el profesional
propietario y el administrador; y valoración con el cliente propietario de una
solicitud finalizada. `PATCH /solicitudes/{id}/aceptar` y `PATCH
/solicitudes/{id}/rechazar` se prueban con el cliente dueño de una solicitud
presupuestada; `PATCH /solicitudes/{id}/finalizar` con el profesional dueño de
una solicitud aceptada; y `PATCH /usuarios/{id}/desactivar` con el
administrador.

Los casos 404 cubren: categoría inexistente en `PATCH /categorias/{id}`;
categoría inexistente en `POST /servicios`; servicio inexistente y servicio
ajeno en `PATCH /servicios/{id}`; servicio inexistente e inactivo en
`POST /solicitudes`; solicitud inexistente y solicitudes ajenas en `GET
/solicitudes/{id}`; solicitud inexistente o ajena en `PATCH
/solicitudes/{id}/presupuesto`; perfil inexistente en `GET
/perfiles/{id}/valoraciones`; solicitud inexistente o ajena en `PATCH
/solicitudes/{id}/aceptar`, `PATCH /solicitudes/{id}/rechazar` y `PATCH
/solicitudes/{id}/finalizar`; y usuario inexistente en `PATCH
/usuarios/{id}/desactivar`.
