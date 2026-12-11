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

Copiar `.env.example` a `.env` y ajustar los valores locales. No guardar `.env` en Git. Luego levantar los servicios:

```bash
docker compose up -d --build
```

La API queda disponible en `http://localhost:8000`; la documentación interactiva está en `http://localhost:8000/docs` y el control básico de salud en `/health`.

## Verificación de la infraestructura

La verificación se realiza por separado: Compose, PostgreSQL y FastAPI. Un contenedor iniciado no prueba por sí solo que PostgreSQL acepte conexiones, y `/health` no prueba la conexión de la API con la base.

### 1. Preparar y levantar Compose

Docker Compose requiere que `.env` exista porque el servicio `api` lo declara en `env_file`. Crear el archivo a partir del ejemplo:

```bash
cp .env.example .env
```

En PowerShell:

```powershell
Copy-Item .env.example .env
```

Ajustar los valores locales si hace falta. Si se cambia `POSTGRES_PASSWORD`, actualizar también la contraseña de `DATABASE_URL`. No versionar `.env`.

Levantar los servicios:

```bash
docker compose up -d --build
```

Comprobar el estado y revisar los logs:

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

Dentro del contenedor de la API, la URL de la base debe usar el hostname del servicio `db` y el puerto interno `5432`, no `localhost`:

```bash
docker compose exec api python -c "from app.core.config import settings; print(settings.database_url)"
```

La salida debe contener `@db:5432/`.

### 5. Comprobar la persistencia

El volumen nombrado `postgres_data` conserva los datos al detener y recrear el contenedor. Una comprobación posible:

```bash
docker compose exec db psql -U app -d app -c "CREATE TABLE _persistencia_check (id integer);"
docker compose down
docker compose up -d
docker compose ps
docker compose exec db psql -U app -d app -c "SELECT to_regclass('public._persistencia_check');"
docker compose exec db psql -U app -d app -c "DROP TABLE _persistencia_check;"
```

Antes de consultar, esperar a que `db` figure como `healthy` en `docker compose ps`. Después de recrear los contenedores, `to_regclass` debe devolver `_persistencia_check`. `docker compose down` conserva el volumen; `docker compose down -v` lo elimina y borra los datos.

### 6. Detener los servicios

```bash
docker compose down
```

Usar `docker compose down -v` solo si se quiere borrar también el volumen de PostgreSQL.

## Pruebas y estilo

```bash
pytest
ruff check .
ruff format --check .
```

## Migraciones

Crear una revisión luego de definir modelos:

```bash
docker compose exec api alembic revision --autogenerate -m "descripcion"
```

Aplicar migraciones:

```bash
docker compose exec api alembic upgrade head
```

Las tablas se gestionan mediante Alembic; la aplicación no crea tablas automáticamente al iniciar.
