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
