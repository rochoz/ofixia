# Contrato de seguridad

**Estado:** vigente desde el 10/12/2026. Esta versión cierra las definiciones que la anterior dejaba como *PENDIENTE DE DEFINICIÓN*.

**Fuentes:** SRS (RF-01, RNF-04, RNF-05), Roadmap MVP v3.0 (tareas 2.4, 3.13, 4.1, 4.2 y 4.3) y `AGENTS.md`. Si hay contradicción, prevalece el SRS.

**Convención de idioma:** identificadores, docstrings y nombres de archivos en inglés; mensajes de error de la API en español (los ve el usuario final).

## 1. Rutas

| Método | Ruta | Auth requerida | Éxito | Entrada | Salida |
|---|---|---|---|---|---|
| POST | `/registro` | No | 201 | `RegistroRequest` | `UsuarioResponse` |
| POST | `/login` | No | 200 | `LoginRequest` | `TokenResponse` |

- Sin prefijo de módulo y sin barra final.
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
- Cualquier error de decodificación (`jwt.InvalidTokenError`) produce 401.
- Fuera de alcance: refresh token, logout con lista negra, cookies y recuperación de contraseña.

## 7. Dependencias de autenticación y autorización

Ubicación estable: `app/core/dependencies.py`.

```python
bearer_scheme = HTTPBearer(auto_error=False)

def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> AuthenticatedUser: ...

def require_role(*allowed_roles: str) -> Callable[..., AuthenticatedUser]: ...

def ensure_owner(current_user: AuthenticatedUser, owner_id: int) -> None: ...
```

- `get_current_user` decodifica el token, busca el usuario y verifica que exista y esté activo. Devuelve la instancia del modelo `Usuario`.
- `require_role(*roles)` depende de `get_current_user` y restringe por rol. Se usa como `Depends(require_role("administrador"))`.
- `ensure_owner(current_user, owner_id)` declara la firma del **helper de propiedad** previsto en el Roadmap §6.4. **STUB sin implementación**: no ejecuta consultas SQL, no autoriza recursos ni decide todavía entre `403` y `404` ante recurso ajeno (ver política en §7 y §11).
- Identidad para reemplazar en tests: el objeto función `app.core.dependencies.get_current_user`, vía `app.dependency_overrides`.
- El fixture `client_as(rol, usuario)` debe devolver un objeto con `.id`, `.email`, `.rol` y `.activo`.
- Mientras no exista la autenticación real (tarea 4.1), `get_current_user` es un stub que **siempre responde 401**. La firma y la identidad no cambian al implementarlo: solo el cuerpo.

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

Las rutas HTTP que aún no fueron acordadas en el contrato de su módulo se identifican por su operación funcional (sin inventar prefijos ni alias).

| Operación / Ruta | Auth | Rol autorizado | Condición de propiedad | Condición de estado | Fallo auth / rol / propiedad / estado |
|---|---|---|---|---|---|
| `POST /registro` (RF-01) | No | Público | N/A | N/A | Rol `administrador` o inválido: **422**; email duplicado: **409**; límite excedido: **429**. |
| `POST /login` (RF-01) | No | Público | N/A | Usuario `activo = true` | Credenciales inválidas: **401**; inactivo: **403**; límite excedido: **429**. |
| Crear/editar/desactivar categoría (RF-02) — *ruta pendiente* | Sí | `administrador` | N/A | N/A | Auth: **401**; rol: **403**; inexistente: **404**. |
| `PATCH /usuarios/{id}/desactivar` (SRS §2.1) | Sí | `administrador` | N/A | N/A (idempotente: **200** si ya está inactivo) | Auth: **401**; rol: **403**; inexistente: **404**. |
| `PATCH /servicios/{id}/desactivar` (RF-04) | Sí | `profesional` o `administrador` | Profesional: solo servicios propios; administrador: cualquier servicio | N/A | Auth: **401**; cliente y roles no autorizados: **403**; servicio inexistente o ajeno al profesional: **404**. |
| Crear/editar perfil profesional (RF-03): `POST /perfiles`, `PATCH /perfiles/{perfil_id}` | Sí | `profesional` | Solo perfil propio (`usuario_id == current_user.id`). No puede modificar `rol` ni `activo`. | N/A | Auth: **401**; rol: **403**; propiedad: **404** (ocultamiento); inexistente: **404**. |
| `POST /servicios` y `PATCH /servicios/{id}` (RF-04, parte 1) | Sí | `profesional` | Solo servicio del perfil propio para PATCH; en POST se obtiene el perfil propio desde el usuario autenticado | POST: categoría existente y activa; PATCH: categoría nueva existente y activa si se modifica | Auth: **401**; rol: **403**; propiedad: **404** (ocultamiento); inexistente: **404**; categoría inactiva: **409**. |
| `GET /servicios` (RF-05, búsqueda) | Sí | Cualquier rol autenticado | N/A | Solo servicios activos; filtros opcionales por categoría y localidad | Auth: **401**. |
| `GET /perfiles/{perfil_id}/valoraciones` (RF-05) | Sí | Cualquier rol autenticado | N/A | N/A | Auth: **401**; perfil inexistente: **404** (`Perfil no encontrado`); `perfil_id` no numérico: **422**. |
| `POST /solicitudes` (RF-06) | Sí | `cliente` | Solicitud creada para el usuario autenticado | Servicio activo | Auth: **401**; rol: **403**; inexistente o inactivo: **404**; payload inválido o campos adicionales: **422**. |
| `PATCH /solicitudes/{solicitud_id}/presupuesto` (RF-07) | Sí | `profesional` | Solo profesional dueño del servicio (`solicitud.servicio.perfil.usuario_id == current_user.id`) | `estado == "pendiente"` (transición a `presupuestada`) | Auth: **401**; rol: **403**; propiedad: **404** (ocultamiento); estado inválido: **409**; inexistente: **404**; payload inválido: **422**. |
| `PATCH /solicitudes/{solicitud_id}/aceptar`, `PATCH /solicitudes/{solicitud_id}/rechazar` (RF-08) | Sí | `cliente` | Solo cliente creador (`solicitud.cliente_id == current_user.id`) | `estado == "presupuestada"` (transición a `aceptada` o `rechazada`) | Auth: **401**; rol: **403**; propiedad: **404** (ocultamiento); estado inválido: **409**; inexistente: **404**. |
| `PATCH /solicitudes/{solicitud_id}/finalizar` (RF-08) | Sí | `profesional` | Solo profesional dueño del servicio (`servicio.perfil.usuario_id == current_user.id`) | `estado == "aceptada"` (transición a `finalizada`) | Auth: **401**; rol: **403**; propiedad: **404** (ocultamiento); estado inválido: **409**; inexistente: **404**. |
| `POST /solicitudes/{solicitud_id}/valoracion` (RF-09) | Sí | `cliente` | Solo cliente creador (`solicitud.cliente_id == current_user.id`); un profesional no puede valorarse a sí mismo | `estado == "finalizada"` y sin valoración previa (única por solicitud) | Auth: **401**; rol: **403**; propiedad: **404** (ocultamiento); estado inválido o duplicada: **409**; inexistente: **404**; payload inválido (incluye `puntaje` booleano o fuera de 1 a 5): **422**. |
| Listar/consultar solicitudes propias (RF-10) — *ruta pendiente* | Sí | `cliente` o `profesional` | Solo solicitudes propias (creadas por el cliente o recibidas en servicios del profesional) | N/A | Auth: **401**; propiedad: **404** (ocultamiento); inexistente: **404**. |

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

### Pendientes reales de coordinación

| Tema | Con quién | Estado |
|---|---|---|
| Registro del limiter y del router en `app/main.py` (`app.state.limiter`, handler de 429, `include_router`) | Santiago / Michel | Se integra en 4.2/4.3. |
| Política ante recurso existente perteneciente a otro usuario | Equipo | **Adoptada:** **404** cuando sea necesario ocultar su existencia; **403** para falta de rol/permiso cuando no corresponda ocultar existencia. |
| Implementación final y adopción del helper `ensure_owner` (o validación por servicio) | Michel / dueños de módulo | **Pendiente de aprobación.** |
| Rutas HTTP concretas de los módulos fuera de `/registro` y `/login` | Responsables de cada módulo (`docs/contratos-modulos.md`) | **Pendiente de definición**, excepto `POST /solicitudes` (RF-06) y `GET /perfiles/{perfil_id}/valoraciones` (RF-05), formalizados en el contrato de módulos. |

## 12. Responsabilidades

| Componente | Responsable | Alcance |
|---|---|---|
| Contrato de auth, schemas, JWT y firmas | Michel | Definir interfaces antes de la integración. |
| Registro, login, JWT, dependencias y rate limiting | Michel | Implementar según este contrato. |
| Pruebas de contrato | Constanza; revisión Santiago | Mantener los casos visibles; desomitir al integrar. |
| Configuración e integración | Santiago | Revisar config, `main.py` e infraestructura. |

## 13. Verificación del contrato

Estos son los casos que deben pasar al terminar la autenticación real (tarea 4.1):

1. Registro de cliente y de profesional responde 201 y no devuelve el hash.
2. Registro con rol `administrador` responde 422.
3. Registro con email repetido responde 409.
4. Login con credenciales inválidas responde 401.
5. Login de usuario inactivo responde 403.
6. Ruta protegida sin token responde 401.
7. Ruta protegida con token válido y rol incorrecto responde 403.
8. Los endpoints de auth responden 429 al superar el límite.
