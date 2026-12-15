"""Integration checks for the isolated PostgreSQL test database."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated
from uuid import uuid4

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.main import app
from tests.conftest import _assert_isolated_test_db, _resolve_development_database_url

EXPECTED_TABLES = frozenset(
    {
        "usuarios",
        "categorias",
        "perfiles_profesionales",
        "servicios",
        "solicitudes",
        "valoraciones",
    }
)


def test_connection_and_expected_tables(db_session: Session) -> None:
    """The test session connects to PostgreSQL and finds the migrated schema."""
    assert db_session.execute(text("SELECT 1")).scalar_one() == 1
    tables = set(
        db_session.execute(
            text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
        ).scalars()
    )
    assert EXPECTED_TABLES <= tables
    assert "alembic_version" in tables


def test_database_is_at_alembic_head(db_session: Session) -> None:
    """The test database is exactly at the current Alembic head."""
    repo_root = Path(__file__).resolve().parents[1]
    config = Config(str(repo_root / "alembic.ini"))
    config.set_main_option("script_location", str(repo_root / "alembic"))
    expected_head = ScriptDirectory.from_config(config).get_current_head()
    revision = db_session.execute(
        text("SELECT version_num FROM alembic_version LIMIT 1")
    ).scalar_one_or_none()
    assert revision == expected_head


def test_client_with_db_overrides_get_db(
    client_with_db: TestClient,
    db_session: Session,
) -> None:
    """client_with_db wires get_db to the isolated test session."""
    assert client_with_db.get("/health").status_code == 200
    assert get_db in app.dependency_overrides
    assert app.dependency_overrides[get_db]() is db_session


def test_client_with_db_uses_expected_session_over_http(
    client_with_db: TestClient,
    db_session: Session,
) -> None:
    """The original client_with_db fixture supplies its session to HTTP dependencies."""
    original_routes = list(app.router.routes)

    @app.get("/_test_db_session_id")
    def read_session(db: Annotated[Session, Depends(get_db)]) -> dict[str, int]:
        return {"session_id": id(db)}

    try:
        response = client_with_db.get("/_test_db_session_id")
    finally:
        app.router.routes[:] = original_routes

    assert response.status_code == 200
    assert response.json() == {"session_id": id(db_session)}
    assert app.router.routes == original_routes


def test_session_commit_is_not_visible_to_another_connection(
    db_session: Session,
    test_engine: Engine,
) -> None:
    """A session commit stays inside the outer test transaction."""
    marker = f"__isolation_{uuid4().hex}"
    db_session.execute(
        text("INSERT INTO categorias (nombre, activa) VALUES (:nombre, true)"),
        {"nombre": marker},
    )
    db_session.commit()

    with test_engine.connect() as other_connection:
        visible = other_connection.execute(
            text("SELECT count(*) FROM categorias WHERE nombre = :nombre"),
            {"nombre": marker},
        ).scalar_one()

    assert visible == 0


@pytest.fixture
def rollback_probe(test_engine: Engine):
    """Check after db_session teardown that its committed row did not leak."""
    marker = f"__fixture_rollback_{uuid4().hex}"
    yield marker
    with test_engine.connect() as connection:
        leaked = connection.execute(
            text("SELECT count(*) FROM categorias WHERE nombre = :nombre"),
            {"nombre": marker},
        ).scalar_one()
    assert leaked == 0


def test_db_session_fixture_rolls_back_after_teardown(
    rollback_probe,
    db_session: Session,
) -> None:
    """The real db_session fixture rolls back rows after the test finishes."""
    db_session.execute(
        text("INSERT INTO categorias (nombre, activa) VALUES (:nombre, true)"),
        {"nombre": rollback_probe},
    )
    db_session.commit()


def test_db_session_savepoint_is_not_visible_to_another_connection(
    test_engine: Engine,
    db_session: Session,
) -> None:
    """A commit through db_session remains inside its outer test transaction."""
    marker = f"__isolation_{uuid4().hex}"
    db_session.execute(
        text("INSERT INTO categorias (nombre, activa) VALUES (:nombre, true)"),
        {"nombre": marker},
    )
    db_session.commit()

    with test_engine.connect() as other_connection:
        visible = other_connection.execute(
            text("SELECT count(*) FROM categorias WHERE nombre = :nombre"),
            {"nombre": marker},
        ).scalar_one()
    assert visible == 0


def test_development_url_resolution_without_env_rejects_same_target(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without .env, an equal process URL is still compared and rejected."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("TEST_DATABASE_URL", raising=False)
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql+psycopg://app:secret@localhost:5432/app"
    )
    development_url = _resolve_development_database_url(
        os.environ["DATABASE_URL"], {}
    )
    with pytest.raises(RuntimeError, match="misma base de datos"):
        _assert_isolated_test_db(development_url, development_url)


def test_development_url_resolution_without_env_allows_different_target(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without .env, a distinct process URL preserves the isolation decision."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("TEST_DATABASE_URL", raising=False)
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql+psycopg://app:secret@localhost:5432/app"
    )
    development_url = _resolve_development_database_url(
        os.environ["DATABASE_URL"], {}
    )
    test_url = "postgresql+psycopg://test:secret@127.0.0.1:5434/test"
    _assert_isolated_test_db(test_url, development_url)


def test_missing_development_url_fails_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing DATABASE_URL cannot silently disable the isolation guard."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("TEST_DATABASE_URL", raising=False)
    development_url = _resolve_development_database_url(None, {})
    assert development_url is None
    with pytest.raises(RuntimeError, match="No se pudo determinar DATABASE_URL"):
        _assert_isolated_test_db(
            "postgresql+psycopg://test:secret@127.0.0.1:5434/test",
            development_url,
        )


def test_development_url_resolution_from_env_file() -> None:
    """The usual .env configuration remains supported when process env is absent."""
    env_url = "postgresql+psycopg://app:secret@localhost:5432/app"
    assert _resolve_development_database_url(None, {"DATABASE_URL": env_url}) == env_url


def test_test_fixtures_use_alembic_prepared_schema_only() -> None:
    """The test infrastructure must not create tables outside Alembic."""
    forbidden = "create" + "_all"
    repo_root = Path(__file__).resolve().parents[1]
    sources = [
        repo_root / "app",
        repo_root / "alembic",
        Path(__file__).with_name("conftest.py"),
    ]
    for source in sources:
        files = source.rglob("*.py") if source.is_dir() else (source,)
        for file in files:
            source_text = file.read_text(encoding="utf-8")
            assert forbidden not in source_text, f"{file} usa {forbidden}()"
