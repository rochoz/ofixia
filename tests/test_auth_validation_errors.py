"""Regression tests for sensitive data in authentication validation errors."""

import pytest
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app


@pytest.fixture
def validation_client(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> TestClient:
    """Avoid database access when testing requests rejected before the endpoint."""
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: None)
    return client


@pytest.mark.parametrize(
    ("path", "payload", "secret", "missing"),
    [
        (
            "/registro",
            {"email": "reg@example.com", "password": "reg-secret-9841"},
            "reg-secret-9841",
            "rol",
        ),
        ("/login", {"password": "login-secret-6257"}, "login-secret-6257", "email"),
    ],
)
def test_missing_auth_field_does_not_expose_password(
    validation_client: TestClient, path: str, payload: dict, secret: str, missing: str
) -> None:
    response = validation_client.post(path, json=payload)

    assert response.status_code == 422
    assert secret not in response.text
    assert response.json()["detail"] == [
        {"type": "missing", "loc": ["body", missing], "msg": "Field required"}
    ]


@pytest.mark.parametrize("path", ["/registro", "/login"])
def test_invalid_password_does_not_expose_input(
    validation_client: TestClient, path: str
) -> None:
    secret = f"invalid-secret-4826-{path[1:]}"
    response = validation_client.post(
        path,
        json={
            "email": "test@example.com",
            "password": {"value": secret},
            "rol": "cliente",
        },
    )

    assert response.status_code == 422
    assert secret not in response.text
    assert any(
        error["loc"] == ["body", "password"] for error in response.json()["detail"]
    )


@pytest.mark.parametrize("path", ["/registro", "/login"])
def test_password_byte_limit_does_not_expose_input(
    validation_client: TestClient, path: str
) -> None:
    secret = f"byte-limit-secret-{path[1:]}-" + "é" * 30
    response = validation_client.post(
        path, json={"email": "test@example.com", "password": secret, "rol": "cliente"}
    )

    assert response.status_code == 422
    assert secret not in response.text
    assert f"byte-limit-secret-{path[1:]}-" not in response.text
    assert any(error["loc"] == ["body", "password"] for error in response.json()["detail"])


def test_extra_field_name_does_not_expose_secret(validation_client: TestClient) -> None:
    secret = "extra-secret-7629"
    response = validation_client.post(
        "/registro",
        json={
            "email": "test@example.com",
            "password": "another-secret-3942",
            "rol": "cliente",
            secret: "unexpected",
        },
    )

    assert response.status_code == 422
    assert secret not in response.text
    assert "another-secret-3942" not in response.text
    assert response.json()["detail"][0]["type"] == "extra_forbidden"


def test_malformed_json_does_not_expose_password(validation_client: TestClient) -> None:
    secret = "broken-json-secret-2984"
    response = validation_client.post(
        "/login",
        content='{"password":"' + secret + '"',
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422
    assert secret not in response.text
    assert response.json()["detail"][0]["type"] == "json_invalid"
