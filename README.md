# Ofixia — API REST de marketplace de servicios profesionales

API REST para conectar clientes con profesionales independientes de Misiones, Argentina. Un profesional publica servicios, un cliente solicita presupuestos y ambos gestionan las solicitudes hasta su finalización.

## Tecnologías

Python 3.12, FastAPI, PostgreSQL, SQLAlchemy 2.0, Alembic, Pydantic Settings, bcrypt, JWT (PyJWT), slowapi para rate limiting, Docker Compose, Ruff y Pytest.

## Estructura

- `app/core`: configuración, seguridad (bcrypt y JWT), dependencias de autenticación y autorización, y rate limiting.
- `app/db`: base declarativa, motor y sesiones SQLAlchemy.
- `app/models`: modelos ORM de las seis entidades (Usuario, PerfilProfesional, Categoria, Servicio, Solicitud, Valoracion).
- `app/schemas`: esquemas Pydantic de entrada y salida.
- `app/routers`: endpoints HTTP.
- `app/services`: lógica de negocio de cada módulo.
- `alembic`: configuración, entorno y migraciones.
- `docs`: contratos de seguridad y de módulos, matriz de permisos y guías de tareas.
- `tests`: pruebas automatizadas (ver `tests/README.md`).

## Requisitos

Para ejecutar con contenedores: Docker con Docker Compose. Para ejecutar herramientas localmente: Python 3.12 o compatible con las dependencias.

## Configuración y ejecución

Paso previo obligatorio: copiar `.env.example` a `.env`, reemplazar `SECRET_KEY` por un valor aleatorio y secreto, y configurar `ADMIN_EMAIL` y `ADMIN_PASSWORD_HASH`. No guardar `.env` en Git.

```bash
cp .env.example .env
```

En PowerShell:

```powershell
Copy-Item .env.example .env
```

Variables obligatorias: `DATABASE_URL`, `SECRET_KEY`, `ADMIN_EMAIL` y `ADMIN_PASSWORD_HASH`. En Docker Compose, `DATABASE_URL` se sobrescribe para apuntar al servicio `db`; las otras variables se usan para crear el administrador inicial.

`ADMIN_PASSWORD_HASH` debe contener un hash bcrypt, nunca la contraseña en texto plano. Para generarlo localmente con Python y el paquete `bcrypt` disponible, ejecutar:

```bash
python -m pip install bcrypt
python -c "import bcrypt, getpass; print(bcrypt.hashpw(getpass.getpass('Contraseña del administrador: ').encode(), bcrypt.gensalt()).decode())"
```

El primer comando instala `bcrypt` solo en el entorno Python desde el que se genera el hash. El segundo solicita la contraseña sin mostrarla y devuelve el hash. Copiar ese resultado en `ADMIN_PASSWORD_HASH` dentro de `.env`, entre comillas simples para que Compose preserve los signos `$`, por ejemplo `ADMIN_PASSWORD_HASH='$2b$...'`. El valor del ejemplo es solo una forma de escritura; debe reemplazarse por el hash generado localmente. No guardar ni compartir la contraseña usada.

Para esta configuración de desarrollo, `POSTGRES_USER` y `POSTGRES_PASSWORD` deben usar solo caracteres seguros para URL: letras, números, guion (`-`) y guion bajo (`_`).

### Variables de entorno

Todas las variables están documentadas en `.env.example`.

| Variable | Uso |
| --- | --- |
| `DATABASE_URL` | Conexión de la API y de Alembic a PostgreSQL en desarrollo. |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Inicialización del servicio `db` de Docker Compose. |
| `TEST_DATABASE_URL` | Conexión de Pytest y de Alembic en modo testing a la base de pruebas. |
| `TEST_POSTGRES_DB`, `TEST_POSTGRES_USER`, `TEST_POSTGRES_PASSWORD` | Inicialización del contenedor de `docker-compose.test.yml`. |
| `OFIXIA_MIGRATION_TARGET` | Destino de Alembic: `development` (predeterminado) o `testing`. |
| `SECRET_KEY` | Clave para firmar los JWT (mínimo 32 caracteres). |
| `ALGORITHM` | Algoritmo del JWT (`HS256`). |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Duración del token en minutos (60 por defecto). |
| `RATE_LIMIT_LOGIN` | Límite de intentos de login (`5/minute` por defecto). |
| `RATE_LIMIT_REGISTRO` | Límite de registros (`3/hour` por defecto). |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD_HASH` | Administrador inicial creado por la migración inicial. |

### Conexión a la base de datos según el contexto

- **API con Docker Compose:** `docker-compose.yml` construye `DATABASE_URL` para el servicio `api` usando `POSTGRES_USER`, `POSTGRES_PASSWORD` y `POSTGRES_DB`, con hostname `db` (red interna de Compose). Esta definición tiene precedencia sobre el valor de `.env` dentro del contenedor.
- **Alembic desde el host (Windows/Linux/macOS):** Alembic usa el `DATABASE_URL` definido en `.env`, con hostname `localhost` y el puerto `5432` publicado por el servicio `db`.

Si se modifican las credenciales de PostgreSQL, deben coincidir en `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` y en el `DATABASE_URL` de `.env`; de lo contrario, Alembic no podrá conectarse desde el host.

Modificar `POSTGRES_USER`, `POSTGRES_PASSWORD` o `POSTGRES_DB` en `.env` no reconfigura automáticamente una base de datos que ya fue inicializada en el volumen `postgres_data`; PostgreSQL aplica esos valores solo en la inicialización del volumen. Para aplicar credenciales nuevas sobre una base ya inicializada, hay que actualizar la base existente o reinicializar el volumen (ver “Comprobar la persistencia” / “Detener los servicios”).

### Levantar los servicios

Compose inicia PostgreSQL, espera a que el healthcheck indique que está saludable, ejecuta el servicio de una sola ejecución `migrate` con `alembic upgrade head` y solo entonces inicia la API. Si la migración falla, la API no inicia.

```bash
docker compose up -d --build
```

La API queda disponible en `http://localhost:8000`; la documentación interactiva está en `http://localhost:8000/docs` y el control básico de salud en `/health`. El contenedor `migrate` queda finalizado con código 0 cuando Alembic termina correctamente.

Para probar el arranque desde una base vacía sin reutilizar el volumen de otro proyecto Compose, usar un nombre de proyecto separado:

```bash
docker compose -p ofixia-empty-test up -d --build
docker compose -p ofixia-empty-test ps -a
docker compose -p ofixia-empty-test logs migrate
curl http://localhost:8000/health
```

El proyecto separado crea un volumen propio. Si los puertos 5432 u 8000 ya están ocupados, liberar esos puertos o ajustar sus publicaciones antes de iniciar la prueba.

## Verificación de la infraestructura

La verificación se realiza por separado: Compose, PostgreSQL y FastAPI. Un contenedor iniciado no prueba por sí solo que PostgreSQL acepte conexiones, y `/health` no prueba la conexión de la API con la base.

Antes de verificar, completar la configuración de `.env` y levantar los servicios como se indica en [Configuración y ejecución](#configuración-y-ejecución).

### 1. Confirmar el estado de los servicios

```bash
docker compose ps
docker compose logs --tail=50 db
docker compose logs --tail=50 api
```

`docker compose ps -a` debe mostrar `db` como `healthy`, `migrate` finalizado con código 0 y `api` en ejecución. Para investigar una migración fallida, consultar `docker compose logs migrate`.

### 2. Verificar PostgreSQL

Ejecutar `pg_isready` dentro del contenedor de PostgreSQL:

```bash
docker compose exec db pg_isready -U app -d app
```

La salida esperada termina en `accepting connections`. Si se cambiaron `POSTGRES_USER` o `POSTGRES_DB` en `.env`, usar esos valores. Esta comprobación es independiente de la respuesta HTTP de la API.

### 3. Verificar FastAPI

```bash
curl http://localhost:8000/health
```

En PowerShell:

```powershell
Invoke-RestMethod http://localhost:8000/health
```

La respuesta esperada es `{"status":"ok"}`. La documentación interactiva está en `http://localhost:8000/docs`.

`/health` solo comprueba que FastAPI responde. No comprueba que PostgreSQL esté disponible ni que la aplicación pueda conectarse a la base.

### 4. Comprobar la configuración de conexión

Dentro del contenedor de la API, la conexión debe resolver al hostname del servicio `db` (no a `localhost`). Para comprobarlo sin exponer credenciales:

```bash
docker compose exec api python -c "from sqlalchemy.engine import make_url; from app.core.config import settings; print(make_url(settings.database_url).host)"
```

La salida esperada es `db`.

Esta comprobación confirma la configuración efectiva de la API en Docker Compose. No confirma la conexión real a PostgreSQL ni reemplaza la verificación de Alembic desde el host, que usa el `DATABASE_URL` de `.env` con hostname `localhost`.

### 5. Comprobar la persistencia

El volumen nombrado `postgres_data` conserva los datos al detener y recrear el contenedor. Una comprobación posible (usa `app` como valor predeterminado de `POSTGRES_USER` y `POSTGRES_DB`; si se personalizaron, reemplazar esos valores por los configurados en `.env`):

```bash
docker compose exec db psql -U app -d app -c "CREATE TABLE _persistencia_check (id integer);"
docker compose down
docker compose up -d
docker compose ps
docker compose exec db psql -U app -d app -c "SELECT to_regclass('public._persistencia_check');"
docker compose exec db psql -U app -d app -c "DROP TABLE _persistencia_check;"
```

Antes de consultar, esperar a que `db` figure como `healthy` en `docker compose ps`. Después de recrear los contenedores, `to_regclass` debe devolver `_persistencia_check`. `docker compose down` conserva el volumen. `docker compose down -v` elimina el volumen y destruye los datos persistidos; debe usarse solo cuando se quiera reinicializar la base de datos y se haya confirmado que no se necesita conservar su contenido.

### 6. Detener los servicios

```bash
docker compose down
```

`docker compose down -v` elimina también el volumen `postgres_data` y destruye los datos persistidos. Debe usarse solo cuando se quiera reinicializar la base de datos y se haya confirmado que no se necesita conservar su contenido.

## Usuario administrador de demo

La migración inicial (`alembic/versions/20261212_01_initial_schema_and_seed.py`) crea:

- Un usuario `administrador` con `ADMIN_EMAIL` y `ADMIN_PASSWORD_HASH` tomados de las variables de entorno al aplicar la migración.
- Cuatro categorías de demo activas: Electricidad, Plomería, Carpintería y Pintura.

El administrador no puede registrarse por `POST /registro`; su única vía de alta es la migración. Para obtener su token, iniciar sesión con `ADMIN_EMAIL` y la contraseña usada al generar el hash:

```bash
curl -X POST http://localhost:8000/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin.test@example.com", "password": "la-contrasena-elegida"}'
```

## Endpoints disponibles

| Método | Ruta | Rol | Descripción |
| --- | --- | --- | --- |
| `POST` | `/registro` | público | Alta de cliente o profesional |
| `POST` | `/login` | público | Devuelve el JWT |
| `GET` | `/health` | público | Estado del servicio |
| `GET` | `/categorias` | autenticado | Lista categorías activas e inactivas |
| `POST` | `/categorias` | `administrador` | Crea una categoría activa |
| `PATCH` | `/categorias/{id}` | `administrador` | Renombra o desactiva una categoría |
| `POST` | `/servicios` | `profesional` | Publica un servicio en el perfil propio |
| `PATCH` | `/servicios/{id}` | `profesional` dueño | Edita un servicio propio |
| `POST` | `/solicitudes` | `cliente` | Solicita un presupuesto sobre un servicio activo |

Las rutas protegidas esperan `Authorization: Bearer <token>`. Los contratos completos están en `docs/contratos-seguridad.md`, `docs/contratos-modulos.md` y la matriz de permisos en `docs/matriz-permisos.md`.

## Ejemplos por módulo

Los ejemplos usan `http://localhost:8000` y `curl`. Para cada rol, guardar el token de `/login` en una variable.

### Autenticación

Registro de un cliente (201). Solo se permite `cliente` o `profesional`; `administrador` responde 422. Un email repetido responde 409.

```bash
curl -X POST http://localhost:8000/registro \
  -H "Content-Type: application/json" \
  -d '{"email": "ana@example.com", "password": "secreto123", "rol": "cliente"}'
```

```json
{"id": 2, "email": "ana@example.com", "rol": "cliente", "activo": true}
```

Login (200). Email inexistente y contraseña incorrecta responden el mismo 401; una cuenta inactiva responde 403.

```bash
curl -X POST http://localhost:8000/login \
  -H "Content-Type: application/json" \
  -d '{"email": "ana@example.com", "password": "secreto123"}'
```

```json
{"access_token": "eyJ...", "token_type": "bearer"}
```

```bash
TOKEN="eyJ..."
```

`/registro` permite 3 intentos por hora y `/login` 5 por minuto; al excederlos responde 429 con `{"detail": "Demasiados intentos. Probá de nuevo más tarde"}`. La contraseña debe tener entre 8 y 72 bytes UTF-8.

### Categorías

Listar categorías (cualquier usuario autenticado):

```bash
curl http://localhost:8000/categorias \
  -H "Authorization: Bearer $TOKEN"
```

Crear una categoría (solo `administrador`, 201):

```bash
curl -X POST http://localhost:8000/categorias \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"nombre": "Jardinería"}'
```

```json
{"id": 5, "nombre": "Jardinería", "activa": true}
```

Renombrar o desactivar (solo `administrador`, 200):

```bash
curl -X PATCH http://localhost:8000/categorias/5 \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"activa": false}'
```

### Servicios

Publicar un servicio (solo `profesional`, 201). La categoría debe existir y estar activa; el servicio se crea en el perfil del usuario autenticado y queda activo.

```bash
curl -X POST http://localhost:8000/servicios \
  -H "Authorization: Bearer $PROFESIONAL_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"titulo": "Instalación eléctrica", "descripcion": "Cambio de tablero y tomacorrientes", "categoria_id": 1}'
```

```json
{"id": 1, "categoria_id": 1, "titulo": "Instalación eléctrica", "descripcion": "Cambio de tablero y tomacorrientes", "condiciones": null, "activo": true}
```

Editar un servicio propio (solo el profesional dueño, 200). Un servicio inexistente o de otro profesional responde 404.

```bash
curl -X PATCH http://localhost:8000/servicios/1 \
  -H "Authorization: Bearer $PROFESIONAL_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"condiciones": "Garantía de 30 días"}'
```

### Solicitudes

Solicitar un presupuesto (solo `cliente`, 201). El servicio debe existir y estar activo; la solicitud nace en estado `pendiente` y el cliente se toma del token.

```bash
curl -X POST http://localhost:8000/solicitudes \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"servicio_id": 1, "mensaje": "Necesito un presupuesto"}'
```

```json
{"id": 1, "cliente_id": 2, "servicio_id": 1, "mensaje": "Necesito un presupuesto", "monto_presupuesto": null, "fecha_reunion": null, "estado": "pendiente"}
```

### Errores comunes

| Código | Cuándo | Respuesta |
| --- | --- | --- |
| 401 | Token ausente, inválido, vencido o usuario inactivo | `{"detail": "Token inválido o vencido"}` y header `WWW-Authenticate: Bearer` |
| 403 | Rol sin permiso para la operación | `{"detail": "No tenés permisos para esta acción"}` |
| 404 | Recurso inexistente, inactivo o de otro usuario (ocultamiento) | `{"detail": "..."}` |
| 409 | Conflicto (email o nombre de categoría duplicado, categoría inactiva) | `{"detail": "..."}` |
| 422 | Payload inválido o con campos no permitidos | Error de validación de FastAPI |
| 429 | Se superó el límite de intentos | `{"detail": "Demasiados intentos. Probá de nuevo más tarde"}` |

## Pruebas y estilo

Las pruebas de base de datos usan una PostgreSQL aislada en el puerto `5434` (`docker-compose.test.yml`) y la variable `TEST_DATABASE_URL`. El procedimiento completo —levantar la base de testing, aplicar migraciones en modo testing y ejecutar las pruebas— está en [`tests/README.md`](tests/README.md).

Con `TEST_DATABASE_URL` definida en la sesión:

```bash
pytest
ruff check .
ruff format --check .
```

## Migraciones

Las migraciones se gestionan con Alembic. Docker Compose las aplica automáticamente antes de iniciar la API mediante el servicio de una sola ejecución `migrate`.

Crear una revisión luego de definir modelos:

```bash
docker compose exec api alembic revision --autogenerate -m "descripcion"
```

Aplicar migraciones manualmente cuando sea necesario (dentro del contenedor):

```bash
docker compose exec api alembic upgrade head
```

También pueden ejecutarse desde el host (Windows/Linux/macOS) con el entorno virtual activo y `.env` configurado con `DATABASE_URL` apuntando a `localhost:5432`, siempre que las credenciales coincidan con las de PostgreSQL.

Las tablas se gestionan mediante Alembic; la aplicación no crea tablas automáticamente al iniciar.
