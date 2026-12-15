"""Shared pytest fixtures for isolated module and authorization tests.

Limitations:
    ``client_as(rol, usuario)`` overrides ``app.core.dependencies.get_current_user``
    via ``app.dependency_overrides``. It does NOT validate real JWT signatures,
    token expiration, bcrypt hashing, rate limiting, or ``/login``. Real
    authentication is covered separately once tasks 3.13/4.1/4.2 are integrated.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Generator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session

# Read the development URL from both the process environment and .env without
# modifying .env. The test URL is captured before DATABASE_URL is replaced so
# the isolation guard can compare both targets.
_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
_ENV_VALUES = dotenv_values(_ENV_FILE) if _ENV_FILE.exists() else {}
_PROCESS_DATABASE_URL = os.environ.get("DATABASE_URL")
_TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL") or _ENV_VALUES.get(
    "TEST_DATABASE_URL"
)


def _resolve_development_database_url(
    process_url: str | None,
    env_file_values: Mapping[str, str | None],
) -> str | None:
    """Resolve the effective development URL without weakening isolation checks."""
    # The process environment has precedence over .env, matching Settings.
    return process_url or env_file_values.get("DATABASE_URL")


# Keeping an equal process URL is intentional: it must still be compared with
# TEST_DATABASE_URL instead of being discarded as if it were absent.
_DEV_DATABASE_URL = _resolve_development_database_url(
    _PROCESS_DATABASE_URL, _ENV_VALUES
)

# Point the application at the isolated test database when it is configured.
# Without TEST_DATABASE_URL, use an unreachable placeholder so unit tests can
# import the app without accidentally connecting to development.
if _TEST_DATABASE_URL:
    os.environ["DATABASE_URL"] = _TEST_DATABASE_URL
else:
    os.environ["DATABASE_URL"] = (
        "postgresql+psycopg://test-placeholder:test-placeholder"
        "@127.0.0.1:1/ofixia_unconfigured"
    )
os.environ.setdefault("SECRET_KEY", "test-only-placeholder-secret-key")

_REQUIRED_TABLES = frozenset(
    {
        "usuarios",
        "categorias",
        "perfiles_profesionales",
        "servicios",
        "solicitudes",
        "valoraciones",
    }
)

from app.core.dependencies import AuthenticatedUser, get_current_user  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402

ALLOWED_ROLES = ("administrador", "profesional", "cliente")
_DEFAULT_USER_IDS = {
    "administrador": 1,
    "profesional": 2,
    "cliente": 3,
}


@dataclass(frozen=True)
class SimulatedUser:
    """Lightweight user object satisfying the AuthenticatedUser protocol."""

    id: int
    email: str
    rol: str
    activo: bool = True


def _normalized_host(host: str | None) -> str:
    """Treat loopback host aliases as the same host for isolation checks."""
    if host in (None, "localhost", "127.0.0.1", "::1", "0.0.0.0"):
        return "localhost"
    return host.lower()


def _assert_isolated_test_db(test_url: str, dev_url: str | None) -> None:
    """Abort if TEST_DATABASE_URL points to the configured development database."""
    if not dev_url:
        raise RuntimeError(
            "No se pudo determinar DATABASE_URL. Se rechaza la ejecución para "
            "no omitir la protección de aislamiento entre desarrollo y testing."
        )
    test_parsed = make_url(test_url)
    dev_parsed = make_url(dev_url)
    same_target = (
        _normalized_host(test_parsed.host) == _normalized_host(dev_parsed.host)
        and (test_parsed.port or 5432) == (dev_parsed.port or 5432)
        and test_parsed.database == dev_parsed.database
    )
    if same_target:
        raise RuntimeError(
            "TEST_DATABASE_URL apunta a la misma base de datos que DATABASE_URL. "
            "Usá una base de pruebas aislada (por ejemplo, puerto 5434 con "
            "docker-compose.test.yml) para evitar modificar datos de desarrollo."
        )


def _assert_test_database_migrated(engine: Engine) -> None:
    """Fail clearly when the test database has not been prepared with Alembic."""
    with engine.connect() as connection:
        tables = set(
            connection.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            ).scalars()
        )
        missing_tables = _REQUIRED_TABLES - tables
        if missing_tables:
            missing = ", ".join(sorted(missing_tables))
            pytest.fail(
                "La base de pruebas no tiene las tablas esperadas: "
                f"{missing}. Aplicá las migraciones con el procedimiento "
                "documentado en tests/README.md."
            )
        if "alembic_version" not in tables:
            pytest.fail(
                "La base de pruebas no tiene alembic_version. Aplicá "
                "alembic upgrade head sobre TEST_DATABASE_URL antes de pytest."
            )
        version = connection.execute(
            text("SELECT version_num FROM alembic_version LIMIT 1")
        ).scalar_one_or_none()
        if not version:
            pytest.fail(
                "La base de pruebas no tiene una revisión Alembic aplicada. "
                "Aplicá alembic upgrade head sobre TEST_DATABASE_URL antes de pytest."
            )


def build_simulated_user(rol: str, usuario: Any | None = None) -> AuthenticatedUser:
    """Return the provided user object or build a deterministic default for ``rol``."""
    if rol not in ALLOWED_ROLES:
        raise ValueError(
            f"Rol inválido para simulación: {rol!r}. Permitidos: {', '.join(ALLOWED_ROLES)}."
        )
    if usuario is not None:
        return usuario
    user_id = _DEFAULT_USER_IDS[rol]
    return SimulatedUser(
        id=user_id,
        email=f"{rol}@test.ofixia.invalid",
        rol=rol,
        activo=True,
    )


@pytest.fixture(autouse=True)
def _clean_dependency_overrides() -> Generator[None, None, None]:
    """Snapshot and restore app.dependency_overrides around every test."""
    original_overrides = dict(app.dependency_overrides)
    try:
        yield
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    """HTTP test client for the FastAPI app without simulated authentication."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def client_as(
    client: TestClient,
) -> Generator[Callable[..., TestClient], None, None]:
    """Factory that overrides ``get_current_user`` for the requested role/user.

    Usage:
        def test_example(client_as):
            res = client_as("administrador").get("/ruta-protegida")

    The override is removed automatically when the test finishes.
    """
    had_override = get_current_user in app.dependency_overrides
    previous_override = app.dependency_overrides.get(get_current_user)

    def _as_role(rol: str, usuario: Any | None = None) -> TestClient:
        simulated_user = build_simulated_user(rol, usuario)
        app.dependency_overrides[get_current_user] = lambda: simulated_user
        return client

    try:
        yield _as_role
    finally:
        if had_override:
            app.dependency_overrides[get_current_user] = previous_override
        else:
            app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture(scope="session")
def test_engine() -> Generator[Engine, None, None]:
    """Session-scoped engine for the isolated, already-migrated test database.

    This fixture never runs Alembic. It fails if ``TEST_DATABASE_URL`` is
    missing, if it targets the development database, or if its schema is not
    migrated; preparation is an explicit step documented in tests/README.md.
    """
    if not _TEST_DATABASE_URL:
        pytest.fail(
            "TEST_DATABASE_URL no está configurada. Configurá una base "
            "PostgreSQL aislada (docker-compose.test.yml, puerto 5434) y "
            "aplicá las migraciones antes de ejecutar las pruebas."
        )

    _assert_isolated_test_db(_TEST_DATABASE_URL, _DEV_DATABASE_URL)
    engine = create_engine(_TEST_DATABASE_URL, pool_pre_ping=True)
    try:
        _assert_test_database_migrated(engine)
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def db_session(test_engine: Engine) -> Generator[Session, None, None]:
    """Isolated SQLAlchemy session wrapped in a transaction rolled back on teardown.

    Requires a prepared ``TEST_DATABASE_URL``. The engine fixture validates the
    database before this session is created. Alembic is never run from pytest.
    """
    connection = test_engine.connect()
    transaction = connection.begin()
    # SAVEPOINT lets service code commit/rollback without breaking the outer
    # transaction that isolates each test.
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        autoflush=False,
        expire_on_commit=False,
    )
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client_with_db(
    client: TestClient,
    db_session: Session,
) -> Generator[TestClient, None, None]:
    """TestClient whose ``get_db`` dependency uses the isolated rolled-back session."""
    app.dependency_overrides[get_db] = lambda: db_session
    try:
        yield client
    finally:
        app.dependency_overrides.pop(get_db, None)
