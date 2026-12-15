"""Shared pytest fixtures for isolated module and authorization tests.

Limitations:
    ``client_as(rol, usuario)`` overrides ``app.core.dependencies.get_current_user``
    via ``app.dependency_overrides``. It does NOT validate real JWT signatures,
    token expiration, bcrypt hashing, rate limiting, or ``/login``. Real
    authentication is covered separately once tasks 3.13/4.1/4.2 are integrated.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Generator
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

# Provide harmless fallback values so importing app.main does not crash when
# collecting unit tests without a local .env file. They are never used to
# connect to a real database.
_DEV_DATABASE_URL = os.environ.get("DATABASE_URL")
_TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://test-placeholder:test-placeholder@127.0.0.1:1/ofixia_unconfigured",
)
os.environ.setdefault("SECRET_KEY", "test-only-placeholder-secret-key")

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


def _assert_isolated_test_db(test_url: str, dev_url: str | None) -> None:
    """Abort if TEST_DATABASE_URL points to the configured development database."""
    if not dev_url:
        return
    test_parsed = make_url(test_url)
    dev_parsed = make_url(dev_url)
    same_target = (
        (test_parsed.host or "localhost") == (dev_parsed.host or "localhost")
        and (test_parsed.port or 5432) == (dev_parsed.port or 5432)
        and test_parsed.database == dev_parsed.database
    )
    if same_target:
        raise RuntimeError(
            "TEST_DATABASE_URL apunta a la misma base de datos que DATABASE_URL. "
            "Usá una base de pruebas aislada (por ejemplo, puerto 5433 con "
            "docker-compose.test.yml) para evitar modificar datos de desarrollo."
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


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """Isolated SQLAlchemy session wrapped in a transaction rolled back on teardown.

    Requires ``TEST_DATABASE_URL`` pointing to a PostgreSQL database different
    from ``DATABASE_URL``. Skips safely when ``TEST_DATABASE_URL`` is unset.
    """
    if not _TEST_DATABASE_URL:
        pytest.skip(
            "TEST_DATABASE_URL no está configurada; se requiere una base de "
            "pruebas aislada (distinta de desarrollo) para tests con DB."
        )

    _assert_isolated_test_db(_TEST_DATABASE_URL, _DEV_DATABASE_URL)

    test_engine = create_engine(_TEST_DATABASE_URL, pool_pre_ping=True)
    connection = test_engine.connect()
    transaction = connection.begin()
    # SAVEPOINT lets service code commit/rollback without breaking the outer
    # transaction that isolates each test.
    testing_session_local = sessionmaker(
        bind=connection,
        class_=Session,
        autoflush=False,
        autocommit=False,
        join_transaction_mode="create_savepoint",
    )
    session = testing_session_local()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
        test_engine.dispose()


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
