# Contrato de seguridad

**Estado:** vigente desde el 10/12/2026; sincronizado con las rutas implementadas en `main` el 19/12/2026. Esta versión cierra las definiciones que la anterior dejaba como *PENDIENTE DE DEFINICIÓN*.

**Fuentes:** SRS (RF-01 a RF-10, RNF-03 a RNF-05), Roadmap MVP v3.0 (tareas 2.4, 3.13, 4.1, 4.2 y 4.3) y `AGENTS.md`. Los contratos de módulos publicados, la matriz de permisos y la implementación integrada sirven como evidencia de las rutas ya acordadas; si hay contradicción, prevalece el SRS.

**Convención de idioma:** identificadores, docstrings y nombres de archivos en inglés; mensajes de error de la API en español (los ve el usuario final).

## 1. Rutas

| Método | Ruta | Auth requerida | Éxito | Entrada | Salida |
|---|---|---|---|---|---|
| GET | `/health` | No | 200 | — | `{"status": "ok"}` |
| POST | `/registro` | No | 201 | `RegistroRequest` | `UsuarioResponse` |
| POST | `/login` | No | 200 | `LoginRequest` | `TokenResponse` |
| GET | `/categorias` | Sí, cualquier rol | 200 | — | `list[CategoriaResponse]` |
| POST | `/categorias` | Sí, `administrador` | 201 | `CategoriaCreate` | `CategoriaResponse` |
| PATCH | `/categorias/{categoria_id}` | Sí, `administrador` | 200 | `CategoriaUpdate` | `CategoriaResponse` |
| POST | `/perfiles` | Sí, `profesional` | 201 | `PerfilProfesionalCreate` | `PerfilProfesionalResponse` |
| PATCH | `/perfiles/{perfil_id}` | Sí, `profesional` (perfil propio) | 200 | `PerfilProfesionalUpdate` | `PerfilProfesionalResponse` |
| GET | `/perfiles/{perfil_id}/valoraciones` | Sí, cualquier rol | 200 | — | `list[ValoracionConsultaResponse]` |
| POST | `/servicios` | Sí, `profesional` | 201 | `ServicioCreate` | `ServicioResponse` |
| PATCH | `/servicios/{servicio_id}` | Sí, `profesional` (servicio propio) | 200 | `ServicioUpdate` | `ServicioResponse` |
| PATCH | `/servicios/{servicio_id}/desactivar` | Sí, `profesional` propio o `administrador` | 200 | — | `ServicioResponse` |
| GET | `/servicios` | Sí, cualquier rol | 200 | Filtros opcionales `categoria_id` y `localidad` | `list[ServicioResponse]` |
| POST | `/solicitudes` | Sí, `cliente` | 201 | `SolicitudCreate` | `SolicitudResponse` |
| GET | `/solicitudes` | Sí, `cliente` o `profesional` | 200 | — | `list[SolicitudResponse]` |
| GET | `/solicitudes/{solicitud_id}` | Sí, `cliente` o `profesional` (propia) | 200 | — | `SolicitudResponse` |
| PATCH | `/solicitudes/{solicitud_id}/presupuesto` | Sí, `profesional` (solicitud de su servicio) | 200 | `SolicitudPresupuesto` | `SolicitudResponse` |
| PATCH | `/solicitudes/{solicitud_id}/aceptar` | Sí, `cliente` (solicitud propia) | 200 | — | `SolicitudResponse` |
| PATCH | `/solicitudes/{solicitud_id}/rechazar` | Sí, `cliente` (solicitud propia) | 200 | — | `SolicitudResponse` |
| PATCH | `/solicitudes/{solicitud_id}/finalizar` | Sí, `profesional` (solicitud de su servicio) | 200 | — | `SolicitudResponse` |
| POST | `/solicitudes/{solicitud_id}/valoracion` | Sí, `cliente` (solicitud propia finalizada) | 201 | `ValoracionCreate` | `ValoracionResponse` |
| PATCH | `/usuarios/{usuario_id}/desactivar` | Sí, `administrador` | 200 | — | `UsuarioResponse` |

- Sin prefijo global excepto el de cada módulo y sin barra final en las rutas de módulo.
- `Content-Type: application/json`.
- El registro no emite token. El login no crea usuarios.

## 2. POST /registro

### Entrada

| Campo | Tipo | Obligatorio | Reglas |
|---|---|---|---|
| `email` | email | Sí | Formato válido. Se normaliza a minúsculas y sin espacios. Único en la base. |
| `password` | string | Sí | Entre 8 y 72 **bytes** (límite de bcrypt). |
| `rol` | string | Sí | Solo `cliente` o `profesional`. |

```json
{"email": "ana@example.com", "password": "secreto123", "rol": "cliente"}
```

### Salida (201)

```json
{"id": 1, "email": "ana@example.com", "rol": "cliente", "activo": true}
```

### Reglas

- Según el **SRS (RF-01)**, el request **sí** puede seleccionar uno de los dos roles públicos (`cliente` o `profesional`). El rol `administrador` **no** se puede elegir: el schema `UserRole = Literal["cliente", "profesional"]` rechaza cualquier otro valor con **422**. No existe asignación libre de rol fuera de esos dos valores.
- Un email ya registrado produce **409**.
- La contraseña se guarda únicamente como `password_hash` (bcrypt). Nunca se devuelve el hash ni la contraseña.
- El usuario se crea con `activo = true`.

### Prevención de elevación de privilegios

- El registro público solo permite los roles admitidos por el SRS (`cliente` o `profesional`).
- Ningún usuario puede asignarse el rol `administrador` mediante registro.
- La edición de perfil **no** puede modificar `rol` ni `activo`.
- Los cambios administrativos de privilegios o estado de cuenta corresponden exclusivamente a operaciones autorizadas del sistema (alta inicial de `administrador` por migración; desactivación de usuarios por rol `administrador`).

## 3. POST /login

### Entrada

| Campo | Tipo | Obligatorio |
|---|---|---|
| `email` | email | Sí |
| `password` | string | Sí |

```json
{"email": "ana@example.com", "password": "secreto123"}
```

### Salida (200)

```json
{"access_token": "eyJ...", "token_type": "bearer"}
```

### Reglas

- Email inexistente y contraseña incorrecta producen el **mismo 401** con `Credenciales inválidas`, para no revelar qué emails existen.
- Un usuario inactivo con credenciales correctas produce **403** con `Usuario inactivo`.
- El token se envía después como `Authorization: Bearer <token>`.

## 4. Errores

Formato único: `{"detail": "..."}`. La validación de Pydantic (422) conserva el formato estándar de FastAPI, donde `detail` es una lista.

| Caso | Código | `detail` | Cabecera extra |
|---|---|---|---|
| Email ya registrado | 409 | `El email ya está registrado` | — |
| Payload inválido | 422 | Lista estándar de FastAPI | — |
| Credenciales inválidas | 401 | `Credenciales inválidas` | — |
| Login de usuario inactivo | 403 | `Usuario inactivo` | — |
| Token ausente, inválido o vencido | 401 | `Token inválido o vencido` | `WWW-Authenticate: Bearer` |
| Rol no autorizado | 403 | `No tenés permisos para esta acción` | — |
| Rate limit excedido | 429 | `Demasiados intentos. Probá de nuevo más tarde` | — |

## 5. Contraseñas

- Hash con **bcrypt** (`bcrypt.hashpw` + `bcrypt.gensalt()`).
- Se valida el largo en **bytes** porque bcrypt rechaza más de 72 bytes (comportamiento de bcrypt 5.x). Un password con acentos puede superar los 72 bytes aunque tenga menos de 72 caracteres.
- El hash se verifica con `bcrypt.checkpw`.
- Nunca se registra la contraseña en logs ni se devuelve en respuestas.

## 6. JWT

| Aspecto | Decisión |
|---|---|
| Algoritmo | `HS256` |
| Clave | `SECRET_KEY` (variable de entorno) |
| Expiración | `ACCESS_TOKEN_EXPIRE_MINUTES`, valor por defecto 60 |
| Claims | `sub` (id del usuario como **string**), `rol`, `iat`, `exp` |
| Decodificación | `algorithms=["HS256"]` explícito |

- `sub` va como `str(user.id)`: PyJWT valida que `sub` sea string al decodificar.
- El claim `rol` se emite en el token, pero la autorización no lo toma como fuente de verdad: `get_current_user` carga `Usuario` desde la base y `require_role` evalúa `Usuario.rol`.
- Cualquier error de decodificación (`jwt.InvalidTokenError`) produce 401.
- Fuera de alcance: refresh token, logout con lista negra, cookies y recuperación de contraseña.

## 7. Dependencias de autenticación y autorización

Ubicación estable: `app/core/dependencies.py`.

```python
bearer_scheme = HTTPBearer(auto_error=False)

def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> Usuario: ...

def require_role(*allowed_roles: str) -> Callable[..., AuthenticatedUser]: ...

def ensure_owner(current_user: AuthenticatedUser, owner_id: int) -> None: ...
```

- `get_current_user` está implementado: exige `Authorization: Bearer <token>`, decodifica el JWT, convierte `sub` a `int`, busca ese `Usuario` en la base y verifica que exista y esté activo. Devuelve la instancia del modelo `Usuario`.
- Token ausente, inválido, vencido, con `sub` no convertible o de usuario inexistente/inactivo: **401** con `Token inválido o vencido` y `WWW-Authenticate: Bearer`.
- `require_role(*roles)` depende de `get_current_user`, revalida `activo` y restringe por `Usuario.rol` leído de la base. Se usa como `Depends(require_role("administrador"))`; rol no permitido: **403** con `No tenés permisos para esta acción`.
- `ensure_owner(current_user, owner_id)` sigue siendo un **STUB** (`NotImplementedError`) del helper de propiedad previsto en el Roadmap §6.4: no ejecuta consultas SQL, no autoriza recursos ni se usa en las rutas. La propiedad se comprueba en los servicios de cada módulo con el `usuario_id` autenticado (ver §9 y §11).
- Identidad para reemplazar en tests: el objeto función `app.core.dependencies.get_current_user`, vía `app.dependency_overrides`.
- El fixture `client_as(rol, usuario)` debe devolver un objeto con `.id`, `.email`, `.rol` y `.activo`.

### Por qué `HTTPBearer(auto_error=False)`

La versión pineada de FastAPI (0.115.12) devuelve **403** cuando falta el header si `auto_error=True`, y el contrato exige **401**. Con `auto_error=False` la dependencia recibe `None` y somos nosotros quienes lanzamos el 401 con la cabecera `WWW-Authenticate`.

### Política uniforme 401 / 403 / 404

| Situación | Código | Notas |
|---|---|---|
| Usuario no autenticado (sin token) | **401** | Cabecera `WWW-Authenticate: Bearer`. |
| Token vencido, inválido o malformado | **401** | Cabecera `WWW-Authenticate: Bearer`. |
| Token válido de usuario desactivado | **401** | La credencial ya no autentica. |
| Usuario autenticado con rol incorrecto | **403** | Permisos insuficientes por rol. |
| Login de usuario inactivo (credenciales válidas) | **403** | El problema es el estado de la cuenta, no la credencial. |
| Recurso inexistente | **404** | No se encontró la entidad solicitada. |
| Recurso existente perteneciente a otro usuario | **404** (ocultamiento) / **403** (sin ocultamiento) | Política adoptada: responder **404** cuando corresponda ocultar la existencia del recurso ajeno (ej. solicitudes, perfiles/servicios privados); reservar **403** para falta de rol o permiso requerido cuando no corresponda ocultar la existencia del recurso. |

La diferencia entre login inactivo (**403**) y ruta protegida con usuario desactivado (**401**) es intencional: en el login las credenciales son correctas y el problema es el estado de la cuenta; en una ruta protegida, la credencial ya no autentica.

## 8. Rate limiting

- Librería: `slowapi`, limitado por IP (`get_remote_address`).
- `/login`: 5 solicitudes por minuto. `/registro`: 3 por hora.
- Configurables por entorno: `RATE_LIMIT_LOGIN` (`5/minute`) y `RATE_LIMIT_REGISTRO` (`3/hour`).
- Respuesta al exceder: **429** con el mismo formato `{"detail": "..."}` del resto de la API.
- Limitación conocida: el almacenamiento es en memoria, así que el límite es por proceso. Es suficiente para el MVP.

## 9. Matriz de autorización (endpoint × rol)

Las filas siguientes reflejan las rutas implementadas en `main` y los contratos publicados; no se inventan alias ni prefijos alternativos. `Auth = Sí` implica un JWT Bearer válido de usuario activo: sin él la respuesta es **401**. Un rol no autorizado responde **403** antes de cualquier comprobación de propiedad.

| Operación / Ruta | Auth | Rol autorizado | Condición de propiedad | Condición de estado | Fallo auth / rol / propiedad / estado / validación |
|---|---|---|---|---|---|
| `GET /health` | No | Público | N/A | N/A | Sin autenticación: **200**. |
| `POST /registro` (RF-01) | No | Público | N/A | N/A | Rol `administrador` o inválido: **422**; email duplicado: **409**; límite excedido: **429**. |
| `POST /login` (RF-01) | No | Público | N/A | Usuario `activo = true` | Credenciales inválidas: **401**; inactivo: **403**; límite excedido: **429**. |
| `GET /categorias` (RF-02) | Sí | Cualquier rol autenticado | N/A | Devuelve categorías activas e inactivas | Auth: **401**. |
| `POST /categorias` (RF-02) | Sí | `administrador` | N/A | Se crea con `activa = true` | Auth: **401**; rol: **403**; nombre duplicado: **409**; payload inválido: **422**. |
| `PATCH /categorias/{categoria_id}` (RF-02) | Sí | `administrador` | N/A | No permite reactivar; desactivar de nuevo es idempotente (**200**) | Auth: **401**; rol: **403**; inexistente: **404**; nombre duplicado: **409**; payload inválido: **422**. |
| `PATCH /usuarios/{usuario_id}/desactivar` (SRS §2.1) | Sí | `administrador` | N/A (no aplica propiedad: el administrador puede desactivar cualquier usuario) | N/A (idempotente: **200** si ya está inactivo) | Auth: **401**; rol: **403**; inexistente: **404**. |
| `POST /perfiles` (RF-03) | Sí | `profesional` | El perfil se vincula al usuario autenticado; no se acepta `usuario_id` en el body | N/A | Auth: **401**; rol: **403**; perfil duplicado: **409**; payload inválido: **422**. |
| `PATCH /perfiles/{perfil_id}` (RF-03) | Sí | `profesional` | Solo perfil propio (`perfil.usuario_id == current_user.id`); no se pueden modificar `rol`, `activo` ni pertenencia | N/A | Auth: **401**; rol: **403**; propiedad o inexistente: **404** (ocultamiento); payload inválido: **422**. |
| `GET /perfiles/{perfil_id}/valoraciones` (RF-05) | Sí | Cualquier rol autenticado | N/A (consulta disponible para cualquier rol autenticado) | Solo valoraciones de las solicitudes de los servicios de ese perfil | Auth: **401**; perfil inexistente: **404** (`Perfil no encontrado`); `perfil_id` no numérico: **422**. |
| `POST /servicios` (RF-04) | Sí | `profesional` | El perfil se obtiene del usuario autenticado; no se acepta `perfil_id` ni `activo` en el body | Categoría existente y activa; el servicio se crea activo | Auth: **401**; rol: **403**; perfil o categoría inexistente: **404**; categoría inactiva: **409**; payload inválido: **422**. |
| `PATCH /servicios/{servicio_id}` (RF-04) | Sí | `profesional` | Solo servicio del perfil propio (`servicio.perfil.usuario_id == current_user.id`) | Si se cambia `categoria_id`, debe existir y estar activa | Auth: **401**; rol: **403**; propiedad o inexistente: **404** (ocultamiento); categoría inexistente: **404**; categoría inactiva: **409**; payload inválido: **422**. |
| `PATCH /servicios/{servicio_id}/desactivar` (RF-04) | Sí | `profesional` o `administrador` | Profesional: solo servicios propios; administrador: cualquier servicio | Marca `activo = false`; desactivar de nuevo es idempotente (**200**) | Auth: **401**; cliente y roles no autorizados: **403**; servicio inexistente o ajeno al profesional: **404** (ocultamiento). |
| `GET /servicios` (RF-05, búsqueda) | Sí | Cualquier rol autenticado | N/A | Solo servicios activos; filtros opcionales por categoría y localidad | Auth: **401**; filtros inválidos: **422**; sin coincidencias: **200** con lista vacía. |
| `POST /solicitudes` (RF-06) | Sí | `cliente` | El cliente se obtiene del usuario autenticado; no se acepta `cliente_id` ni `estado` en el body | Servicio activo; estado inicial `pendiente` fijado por el servidor | Auth: **401**; rol: **403**; servicio inexistente o inactivo: **404**; payload inválido o campos adicionales: **422**. |
| `GET /solicitudes` (RF-10) | Sí | `cliente` o `profesional`; `administrador`: **403** | Cliente: solo solicitudes creadas por él; profesional: solo solicitudes de sus servicios | N/A | Auth: **401**; rol: **403**. |
| `GET /solicitudes/{solicitud_id}` (RF-10) | Sí | `cliente` o `profesional`; `administrador`: **403** | Cliente: `solicitud.cliente_id == current_user.id`; profesional: `solicitud.servicio.perfil.usuario_id == current_user.id` | N/A | Auth: **401**; rol: **403**; propiedad o inexistente: **404** (ocultamiento); `solicitud_id` no numérico: **422**. |
| `PATCH /solicitudes/{solicitud_id}/presupuesto` (RF-07) | Sí | `profesional` | Solo profesional dueño del servicio (`solicitud.servicio.perfil.usuario_id == current_user.id`) | `estado == "pendiente"` (transición a `presupuestada`) | Auth: **401**; rol: **403**; propiedad o inexistente: **404** (ocultamiento); estado inválido: **409**; payload inválido: **422**. |
| `PATCH /solicitudes/{solicitud_id}/aceptar` y `PATCH /solicitudes/{solicitud_id}/rechazar` (RF-08) | Sí | `cliente` | Solo cliente creador (`solicitud.cliente_id == current_user.id`) | `estado == "presupuestada"` (transición a `aceptada` o `rechazada`) | Auth: **401**; rol: **403**; propiedad o inexistente: **404** (ocultamiento); estado inválido: **409**. |
| `PATCH /solicitudes/{solicitud_id}/finalizar` (RF-08) | Sí | `profesional` | Solo profesional dueño del servicio (`solicitud.servicio.perfil.usuario_id == current_user.id`) | `estado == "aceptada"` (transición a `finalizada`) | Auth: **401**; rol: **403**; propiedad o inexistente: **404** (ocultamiento); estado inválido: **409**. |
| `POST /solicitudes/{solicitud_id}/valoracion` (RF-09) | Sí | `cliente` | Solo cliente creador (`solicitud.cliente_id == current_user.id`); un profesional no puede valorarse a sí mismo | `estado == "finalizada"` y sin valoración previa (única por solicitud) | Auth: **401**; rol: **403**; propiedad o inexistente: **404** (ocultamiento); estado inválido o duplicada: **409**; payload inválido (incluye `comentario` ausente/vacío y `puntaje` booleano o fuera de 1 a 5): **422**. |

Autorización por rol no reemplaza autorización por propiedad: cada endpoint que recibe un id de recurso debe verificar que pertenezca al usuario autenticado. No se confía en ids enviados por el cliente.

## 10. Fuera de alcance

- Auto-registro de administrador (se crea por migración, tarea 2.7).
- Refresh tokens, logout, cookies, recuperación de contraseña.
- Verificación de email.
- Mensajes de error distintos para email inexistente y contraseña incorrecta.

## 11. Estado de coordinación y pendientes

### Confirmados contra el repositorio

| Tema | Evidencia | Estado |
|---|---|---|
| Módulo y clase del modelo `Usuario` | `app/models/usuario.py` (`class Usuario`, atributos `id` → columna `id_usuario`, `email`, `password_hash`, `rol`, `activo`) | **Confirmado** (compatible con `AuthenticatedUser`). |
| Tipo y valores de `Usuario.rol` | `app/models/usuario.py` (`String`, `nullable=False`), migración `20261212_01` (`rol="administrador"`), `app/schemas/auth.py` (`"cliente"`, `"profesional"`) | **Confirmado** (`"cliente"`, `"profesional"`, `"administrador"`). |
| Implementación de `get_current_user` y `require_role` | `app/core/dependencies.py` | **Confirmado**: JWT Bearer, usuario activo cargado desde la base, **401** ante token inválido o usuario inactivo y **403** ante rol no permitido. |
| Integración del limiter y de los routers | `app/main.py`, `app/core/rate_limit.py`, `app/routers/` | **Confirmado**: `app.state.limiter`, handler de 429, router de autenticación y routers de módulos incorporados. |
| Rutas HTTP, roles y códigos | `app/routers/`, `docs/contratos-modulos.md`, `docs/matriz-permisos.md` | **Confirmado** para las rutas listadas en §1 y §9. |
| Propiedad de recursos | `app/services/` | Confirmado: perfiles, servicios, solicitudes y valoraciones verifican la propiedad utilizando el usuario autenticado y las relaciones correspondientes en la base de datos. No se confía en identificadores de propietario proporcionados por el cliente. |

### Pendientes reales de coordinación

| Tema | Con quién | Estado |
|---|---|---|
| Política ante recurso existente perteneciente a otro usuario | Equipo | **Adoptada:** **404** cuando sea necesario ocultar su existencia; **403** para falta de rol/permiso cuando no corresponda ocultar existencia. |
| Implementación final y adopción del helper `ensure_owner` (o decisión formal de no usarlo) | Michel / dueños de módulo | **Pendiente de aprobación.** El helper sigue como stub; la propiedad ya se comprueba en los servicios de cada módulo. |

Las operaciones que antes figuraban como *ruta pendiente* ya están documentadas en §1 y §9; este contrato no mantiene rutas sin definir.

## 12. Responsabilidades

| Componente | Responsable | Alcance |
|---|---|---|
| Contrato de auth, schemas, JWT y firmas | Michel | Definir interfaces antes de la integración. |
| Registro, login, JWT, dependencias y rate limiting | Michel | Implementar según este contrato. |
| Pruebas de contrato | Constanza; revisión Santiago | Mantener los casos visibles; desomitir al integrar. |
| Configuración e integración | Santiago | Revisar config, `main.py` e infraestructura. |

## 13. Verificación del contrato

Casos que cubren la verificación del contrato sobre la versión integrada:

1. Registro de cliente y de profesional responde 201 y no devuelve `password_hash`.
2. Registro con rol `administrador` o con campos adicionales responde 422.
3. Registro con email repetido responde 409.
4. Login con credenciales inválidas responde 401; login de usuario inactivo responde 403.
5. `/login` y `/registro` responden 429 al superar el límite configurado.
6. Ruta protegida sin token, con token inválido/vencido o de usuario inactivo responde 401 con `WWW-Authenticate: Bearer`.
7. Ruta protegida con token válido y rol no autorizado responde 403 antes de comprobar propiedad.
8. Categorías: solo `administrador` crea, edita y desactiva; inexistente: 404; nombre duplicado: 409; payload inválido: 422.
9. Perfil: creación y edición solo del profesional; perfil ajeno o inexistente: 404; perfil duplicado en la creación: 409.
10. Servicios: publicación y edición solo del perfil propio; desactivación del propio servicio o por administrador; ajeno o inexistente: 404; categoría inactiva: 409.
11. `GET /servicios` devuelve solo servicios activos, combina filtros y responde 422 con filtros inválidos.
12. `GET /perfiles/{perfil_id}/valoraciones` devuelve solo `puntaje`, `comentario` y `fecha`; perfil inexistente: 404.
13. Solicitudes: el `cliente` crea y ve las propias; el `profesional` ve y atiende las de sus servicios; `administrador`: 403; ajena o inexistente: 404.
14. Transiciones inválidas de `Solicitud` responden 409; `rechazada` y `finalizada` son estados terminales.
15. Valoración: solo el cliente creador de una solicitud finalizada, una vez; ajena o inexistente: 404; no finalizada o duplicada: 409; payload inválido (incluye `comentario` ausente/vacío y `puntaje` booleano o fuera de 1 a 5): 422.
16. `PATCH /usuarios/{usuario_id}/desactivar`: solo administrador; usuario inexistente: 404; usuario ya inactivo: 200.
17. Ninguna respuesta expone contraseñas, hashes ni datos privados de solicitudes ajenas.
