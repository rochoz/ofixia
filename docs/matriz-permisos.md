# Matriz de permisos endpoint x rol (tarea 5.4)

- **Responsable:** Michel Garay
- **Colaboradora:** Constanza Mondadori (pruebas de 5.3)
- **Fecha:** mié 16/12/2026
- **Fuente:** `docs/contratos-seguridad.md` y contratos de cada módulo en `docs/contratos-modulos.md`

La matriz se prueba en `tests/test_matriz_permisos.py`. Los tests de cada módulo
(`tests/routers/`, `tests/test_solicitudes.py`, `tests/test_auth.py`) cubren
además los casos de exito y validaciones propios de su módulo.

## Endpoints publicos

| Endpoint | Sin token | Notas |
| --- | --- | --- |
| `POST /registro` | 201 | Solo permite `cliente` o `profesional`; `administrador` responde 422 |
| `POST /login` | 200 / 401 | 401 con credenciales invalidas; 403 si la cuenta esta inactiva |
| `GET /health` | 200 | Sin autenticacion |

## Matriz endpoint x rol

| Endpoint | `cliente` | `profesional` | `administrador` | Sin token | Errores de recurso o propiedad |
| --- | --- | --- | --- | --- | --- |
| `GET /categorias` | 200 | 200 | 200 | 401 | — |
| `POST /categorias` | 403 | 403 | 201 | 401 | 409 nombre duplicado; 422 payload invalido |
| `PATCH /categorias/{id}` | 403 | 403 | 200 | 401 | 404 inexistente; 409 nombre duplicado; 422 payload invalido |
| `POST /servicios` | 403 | 201 | 403 | 401 | 404 perfil o categoria inexistente; 409 categoria inactiva |
| `PATCH /servicios/{id}` | 403 | 200 | 403 | 401 | 404 inexistente o ajeno (ocultamiento); 409 categoria inactiva |
| `POST /solicitudes` | 201 | 403 | 403 | 401 | 404 servicio inexistente o inactivo |

Los 403 responden `{"detail": "No tenés permisos para esta acción"}`. Los 401
responden con el header `WWW-Authenticate: Bearer`.

### Pendiente de integrar: RF-10 (tarea 4.12)

Los endpoints de solicitudes propias estan en la rama
`feature/solicitudes-propias-4.12`, esperando confirmacion del contrato con
Magali. Cuando se integren, se agregan a esta matriz:

| Endpoint | `cliente` | `profesional` | `administrador` | Sin token | Errores de recurso o propiedad |
| --- | --- | --- | --- | --- | --- |
| `GET /solicitudes` | 200 (propias) | 200 (recibidas) | 403 | 401 | — |
| `GET /solicitudes/{id}` | 200 propia | 200 recibida | 403 | 401 | 404 ajena o inexistente (ocultamiento) |

## Pruebas

`tests/test_matriz_permisos.py` recorre los seis endpoints protegidos con los
tres roles:

| Prueba | Que verifica | Casos |
| --- | --- | --- |
| `test_sin_token_responde_401` | 401 y header `WWW-Authenticate` sin token | 6 |
| `test_rol_no_permitido_responde_403` | 403 con cada rol sin permiso | 10 |
| `test_rol_permitido_accede` | Respuesta de exito del rol habilitado | 6 |
| `test_recurso_inexistente_o_ajeno_responde_404` | 404 por recurso inexistente, inactivo o ajeno | 6 |

Total: 28 casos en verde.

Los casos 404 cubren: categoria inexistente en `PATCH /categorias/{id}`;
categoria inexistente en `POST /servicios`; servicio inexistente y servicio
ajeno en `PATCH /servicios/{id}`; servicio inexistente e inactivo en
`POST /solicitudes`.
