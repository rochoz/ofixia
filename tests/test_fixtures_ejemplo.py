"""Example tests validating shared fixtures from task 2.8.

These tests mount a temporary router only for the duration of this module to
avoid adding non-business endpoints to ``app/main.py``. They verify:
- Health client works without auth.
- ``client_as`` simulates administrador, profesional, and cliente.
- Custom active/inactive user objects can be injected.
- ``app.dependency_overrides`` is cleaned up after each test.
- ``_assert_isolated_test_db`` blocks reusing the development database.
"""

from __future__ import annotations

from collections.abc import Callable, Generator
from typing import Annotated

import pytest
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient

from app.core.dependencies import AuthenticatedUser, get_current_user, require_role
from app.main import app
from tests.conftest import SimulatedUser, _assert_isolated_test_db


@pytest.fixture(autouse=True)
def _mount_example_router() -> Generator[None, None, None]:
    """Mount a minimal router during each test and remove it afterwards."""
    router = APIRouter(prefix="/_test_2_8")

    @router.get("/me")
    def read_me(
        current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    ) -> dict[str, object]:
        return {
            "id": current_user.id,
            "email": current_user.email,
            "rol": current_user.rol,
            "activo": current_user.activo,
        }

    @router.get("/solo-admin")
    def admin_only(
        current_user: Annotated[AuthenticatedUser, Depends(require_role("administrador"))],
    ) -> dict[str, str]:
        return {"rol": current_user.rol}

    original_routes_count = len(app.router.routes)
    app.include_router(router)
    try:
        yield
    finally:
        del app.router.routes[original_routes_count:]


def test_health_endpoint_responds_without_auth(client: TestClient) -> None:
    """The base HTTP test client can call public endpoints."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_protected_route_returns_401_without_override(client: TestClient) -> None:
    """Without client_as, the stub get_current_user still fails closed with 401."""
    response = client.get("/_test_2_8/me")
    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


@pytest.mark.parametrize("rol", ["administrador", "profesional", "cliente"])
def test_client_as_simulates_all_three_roles(
    client_as: Callable[..., TestClient],
    rol: str,
) -> None:
    """client_as overrides get_current_user for each role defined in the SRS."""
    response = client_as(rol).get("/_test_2_8/me")
    assert response.status_code == 200
    body = response.json()
    assert body["rol"] == rol
    assert body["activo"] is True


def test_require_role_allows_admin_and_rejects_others(
    client_as: Callable[..., TestClient],
) -> None:
    """require_role respects the role injected by client_as."""
    assert client_as("administrador").get("/_test_2_8/solo-admin").status_code == 200
    assert client_as("profesional").get("/_test_2_8/solo-admin").status_code == 403
    assert client_as("cliente").get("/_test_2_8/solo-admin").status_code == 403


def test_client_as_accepts_custom_inactive_user(
    client_as: Callable[..., TestClient],
) -> None:
    """Callers can pass an explicit SimulatedUser (including activo=False)."""
    inactive = SimulatedUser(id=99, email="inactivo@test.invalid", rol="cliente", activo=False)
    response = client_as("cliente", usuario=inactive).get("/_test_2_8/me")
    assert response.status_code == 200
    assert response.json() == {
        "id": 99,
        "email": "inactivo@test.invalid",
        "rol": "cliente",
        "activo": False,
    }


def test_client_as_rejects_unknown_role(
    client_as: Callable[..., TestClient],
) -> None:
    """Only SRS roles are accepted by the simulation helper."""
    with pytest.raises(ValueError):
        client_as("superadmin")


def test_dependency_overrides_cleaned_between_tests_step_1(
    client_as: Callable[..., TestClient],
) -> None:
    """Sets an override to ensure the next test does not inherit it."""
    assert client_as("cliente").get("/_test_2_8/me").status_code == 200
    assert get_current_user in app.dependency_overrides


def test_dependency_overrides_cleaned_between_tests_step_2(client: TestClient) -> None:
    """Confirms the override from the previous test was removed."""
    assert get_current_user not in app.dependency_overrides
    assert client.get("/_test_2_8/me").status_code == 401


def test_isolated_test_db_guard_rejects_same_database() -> None:
    """Guard aborts when TEST_DATABASE_URL points to the same dev database."""
    url = "postgresql+psycopg://app:secret@localhost:5432/app"
    with pytest.raises(RuntimeError, match="misma base de datos"):
        _assert_isolated_test_db(url, url)


def test_isolated_test_db_guard_allows_different_port() -> None:
    """Guard allows an isolated PostgreSQL instance such as port 5434."""
    dev_url = "postgresql+psycopg://app:secret@localhost:5432/app"
    test_url = "postgresql+psycopg://app:secret@localhost:5434/app"
    _assert_isolated_test_db(test_url, dev_url)
