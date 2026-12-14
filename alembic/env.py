"""Alembic environment with an explicit development/testing target selection."""

import os
from logging.config import fileConfig
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import engine_from_config, pool
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

from alembic import context

# Load the same .env used by Settings before importing the application. The
# initial migration reads ADMIN_EMAIL and ADMIN_PASSWORD_HASH from os.environ;
# process-level values keep precedence over file values.
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from app import models  # noqa: E402, F401
from app.core.config import settings  # noqa: E402
from app.db.base import Base  # noqa: E402

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

_MIGRATION_TARGET_ENV = "OFIXIA_MIGRATION_TARGET"
_ALLOWED_TARGETS = {"development", "testing"}


def _parse_database_url(url: str) -> URL:
    """Parse a URL without echoing credentials if it is malformed."""
    try:
        return make_url(url)
    except ArgumentError:
        raise RuntimeError(
            "La URL de base de datos configurada no es válida. "
            "Revisá la configuración antes de ejecutar Alembic."
        ) from None


def _normalized_host(host: str | None) -> str:
    """Normalize loopback aliases so the isolation check is meaningful."""
    if host in (None, "localhost", "127.0.0.1", "::1", "0.0.0.0"):
        return "localhost"
    return host.lower()


def _database_target(url: str) -> tuple[str, int, str | None]:
    """Return the non-secret target identity of a database URL."""
    parsed = _parse_database_url(url)
    return (
        _normalized_host(parsed.host),
        parsed.port or 5432,
        parsed.database,
    )


def _assert_testing_target_is_isolated(test_url: str) -> None:
    """Reject testing URLs that point to the development database."""
    if _database_target(test_url) == _database_target(settings.database_url):
        raise RuntimeError(
            "OFIXIA_MIGRATION_TARGET=testing apunta a la misma base de datos "
            "que DATABASE_URL (mismo host, puerto y nombre de base). "
            "Usá una base de testing aislada."
        )


def _assert_testing_url_matches_compose_settings(test_url: str) -> None:
    """Reject a TEST_DATABASE_URL that disagrees with Compose test variables."""
    parsed = _parse_database_url(test_url)
    expected_values = {
        "TEST_POSTGRES_DB": parsed.database,
        "TEST_POSTGRES_USER": parsed.username,
        "TEST_POSTGRES_PASSWORD": parsed.password,
    }
    for variable, actual in expected_values.items():
        expected = os.environ.get(variable)
        if expected is not None and expected != actual:
            raise RuntimeError(
                f"{variable} no coincide con TEST_DATABASE_URL. "
                "Revisá las variables de testing antes de ejecutar Alembic."
            )


def _migration_url() -> str:
    """Select the only allowed migration target from an explicit mode."""
    target = os.environ.get(_MIGRATION_TARGET_ENV, "development").strip().lower()
    if target not in _ALLOWED_TARGETS:
        raise RuntimeError(
            f"{_MIGRATION_TARGET_ENV} debe ser 'development' o 'testing'."
        )

    if target == "development":
        return settings.database_url

    test_url = settings.test_database_url
    if not test_url:
        raise RuntimeError(
            "OFIXIA_MIGRATION_TARGET=testing requiere TEST_DATABASE_URL. "
            "Definí la URL de la base de pruebas antes de ejecutar Alembic."
        )
    _assert_testing_target_is_isolated(test_url)
    _assert_testing_url_matches_compose_settings(test_url)
    return test_url


migration_url = _migration_url()
config.set_main_option("sqlalchemy.url", migration_url.replace("%", "%%"))
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations without creating an Engine."""
    context.configure(
        url=migration_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations with a live database connection."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
