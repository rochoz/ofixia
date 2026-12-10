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

- El rol administrador **no** se puede elegir: el schema solo acepta los dos valores públicos y cualquier otro produce 422. No existe lógica de asignación libre de rol.
- Un email ya registrado produce **409**.
- La contraseña se guarda únicamente como `password_hash` (bcrypt). Nunca se devuelve el hash ni la contraseña.
- El usuario se crea con `activo = true`.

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
```

- `get_current_user` decodifica el token, busca el usuario y verifica que exista y esté activo. Devuelve la instancia del modelo `Usuario`.
- `require_role(*roles)` depende de `get_current_user` y restringe por rol. Se usa como `Depends(require_role("administrador"))`.
- Identidad para reemplazar en tests: el objeto función `app.core.dependencies.get_current_user`, vía `app.dependency_overrides`.
- El fixture `client_as(rol, usuario)` debe devolver un objeto con `.id`, `.email`, `.rol` y `.activo`.
- Mientras no exista la autenticación real (tarea 4.1), `get_current_user` es un stub que **siempre responde 401**. La firma y la identidad no cambian al implementarlo: solo el cuerpo.

### Por qué `HTTPBearer(auto_error=False)`

La versión pineada de FastAPI (0.115.12) devuelve **403** cuando falta el header si `auto_error=True`, y el contrato exige **401**. Con `auto_error=False` la dependencia recibe `None` y somos nosotros quienes lanzamos el 401 con la cabecera `WWW-Authenticate`.

### Códigos de autenticación

| Situación | Código |
|---|---|
| Sin token | 401 |
| Token vencido, inválido o malformado | 401 |
| Token válido de usuario desactivado | 401 |
| Usuario autenticado con rol incorrecto | 403 |
| Login de usuario inactivo | 403 |

La diferencia entre el último y el anteúltimo es intencional: en el login las credenciales son correctas y el problema es el estado de la cuenta; en una ruta protegida, la credencial ya no autentica.

## 8. Rate limiting

- Librería: `slowapi`, limitado por IP (`get_remote_address`).
- `/login`: 5 solicitudes por minuto. `/registro`: 3 por hora.
- Configurables por entorno: `RATE_LIMIT_LOGIN` (`5/minute`) y `RATE_LIMIT_REGISTRO` (`3/hour`).
- Respuesta al exceder: **429** con el mismo formato `{"detail": "..."}` del resto de la API.
- Limitación conocida: el almacenamiento es en memoria, así que el límite es por proceso. Es suficiente para el MVP.

## 9. Matriz de roles (SRS)

| Rol | Permitido | Límites |
|---|---|---|
| Administrador | Crear/editar/desactivar categorías; desactivar usuarios y servicios. | No solicitar presupuesto ni valorar. Sin auto-registro público. |
| Profesional | Editar su perfil; publicar/editar/desactivar sus servicios; responder solicitudes recibidas, presupuestar, proponer fecha y finalizar aceptadas. | No modificar perfil o servicio ajeno, responder solicitud de un servicio ajeno ni valorarse a sí mismo. |
| Cliente | Buscar y consultar servicios, profesionales y valoraciones; solicitar presupuesto; aceptar o rechazar; valorar una solicitud propia finalizada. | No publicar servicios, no ver solicitudes ajenas, no valorar solicitudes ajenas o no finalizadas. |

Autorización por rol no reemplaza autorización por propiedad: cada endpoint que recibe un id de recurso debe verificar que pertenezca al usuario autenticado. No se confía en ids enviados por el cliente.

## 10. Fuera de alcance

- Auto-registro de administrador (se crea por migración, tarea 2.7).
- Refresh tokens, logout, cookies, recuperación de contraseña.
- Verificación de email.
- Mensajes de error distintos para email inexistente y contraseña incorrecta.

## 11. Pendientes de coordinación

| Tema | Con quién | Estado |
|---|---|---|
| Módulo y clase del modelo: se asume `app/models/usuario.py` con `class Usuario` | Santiago | A confirmar antes del 11/12 |
| Tipo de `Usuario.rol` en la base (`String` o `Enum`) y valores exactos | Santiago | A confirmar antes del 11/12 |
| Registro del limiter y del router en `app/main.py` (`app.state.limiter`, handler de 429, `include_router`) | Santiago | Se integra en 4.2/4.3 |

No son definiciones abiertas del contrato: son datos de implementación de otro módulo que hay que confirmar.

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
