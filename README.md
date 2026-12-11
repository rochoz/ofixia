# Proyecto final — Bootcamp Python Backend

Base técnica inicial para desarrollar el proyecto final cuando se reciba y analice el SRS. No contiene funcionalidades de negocio.

## Tecnologías

Python 3.12, FastAPI, PostgreSQL, SQLAlchemy 2.0, Alembic, Pydantic Settings, Docker Compose, Ruff y Pytest.

## Estructura

- `app/core`: configuración central y espacio para utilidades de seguridad.
- `app/db`: base declarativa, motor y sesiones SQLAlchemy.
- `app/models`, `app/schemas`, `app/routers`: módulos preparados para incorporar los requisitos acordados.
- `alembic`: configuración y entorno de migraciones.
- `tests`: pruebas automatizadas.

## Requisitos

Para ejecutar con contenedores: Docker con Docker Compose. Para ejecutar herramientas localmente: Python 3.12 o compatible con las dependencias.

## Configuración y ejecución

Paso previo obligatorio: copiar `.env.example` a `.env` y reemplazar `SECRET_KEY` por un valor aleatorio y secreto. No guardar `.env` en Git.

```bash
cp .env.example .env
```

En PowerShell:

```powershell
Copy-Item .env.example .env
```

Variables obligatorias: `DATABASE_URL` y `SECRET_KEY`. Si faltan, la aplicación falla al iniciar con un error de validación de configuración.

Para esta configuración de desarrollo, `POSTGRES_USER` y `POSTGRES_PASSWORD` deben usar solo caracteres seguros para URL: letras, números, guion (`-`) y guion bajo (`_`).

### Conexión a la base de datos según el contexto

- **API con Docker Compose:** `docker-compose.yml` construye `DATABASE_URL` para el servicio `api` usando `POSTGRES_USER`, `POSTGRES_PASSWORD` y `POSTGRES_DB`, con hostname `db` (red interna de Compose). Esta definición tiene precedencia sobre el valor de `.env` dentro del contenedor.
- **Alembic desde el host (Windows/Linux/macOS):** Alembic usa el `DATABASE_URL` definido en `.env`, con hostname `localhost` y el puerto `5432` publicado por el servicio `db`.

Si se modifican las credenciales de PostgreSQL, deben coincidir en `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` y en el `DATABASE_URL` de `.env`; de lo contrario, Alembic no podrá conectarse desde el host.

Modificar `POSTGRES_USER`, `POSTGRES_PASSWORD` o `POSTGRES_DB` en `.env` no reconfigura automáticamente una base de datos que ya fue inicializada en el volumen `postgres_data`; PostgreSQL aplica esos valores solo en la inicialización del volumen. Para aplicar credenciales nuevas sobre una base ya inicializada, hay que actualizar la base existente o reinicializar el volumen (ver “Comprobar la persistencia” / “Detener los servicios”).

### Levantar los servicios

```bash
docker compose up -d --build
```

La API queda disponible en `http://localhost:8000`; la documentación interactiva está en `http://localhost:8000/docs` y el control básico de salud en `/health`.

## Verificación de la infraestructura

La verificación se realiza por separado: Compose, PostgreSQL y FastAPI. Un contenedor iniciado no prueba por sí solo que PostgreSQL acepte conexiones, y `/health` no prueba la conexión de la API con la base.

Antes de verificar, completar la configuración de `.env` y levantar los servicios como se indica en [Configuración y ejecución](#configuración-y-ejecución).

### 1. Confirmar el estado de los servicios

```bash
docker compose ps
docker compose logs --tail=50 db
docker compose logs --tail=50 api
```

`docker compose ps` debe mostrar `db` como `healthy` y `api` en ejecución.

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

`/health` solo comprueba que FastAPI responde. No comprueba que PostgreSQL esté disponible ni que la aplicación pueda conectarse a la base. La verificación de la conexión con SQLAlchemy corresponde a la tarea 2.3.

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

## Pruebas y estilo

```bash
pytest
ruff check .
ruff format --check .
```

## Migraciones

Las migraciones se gestionan con Alembic. Por ahora se aplican manualmente (la ejecución automática al iniciar Docker Compose queda pendiente de una etapa posterior).

Crear una revisión luego de definir modelos:

```bash
docker compose exec api alembic revision --autogenerate -m "descripcion"
```

Aplicar migraciones (dentro del contenedor):

```bash
docker compose exec api alembic upgrade head
```

También pueden ejecutarse desde el host (Windows/Linux/macOS) con el entorno virtual activo y `.env` configurado con `DATABASE_URL` apuntando a `localhost:5432`, siempre que las credenciales coincidan con las de PostgreSQL.

Las tablas se gestionan mediante Alembic; la aplicación no crea tablas automáticamente al iniciar.
