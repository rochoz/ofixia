"""Pruebas de integracion de POST /registro.

Usan los fixtures de tests/conftest.py: client_with_db y db_session.
"""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.usuario import Usuario


def get_user(db_session: Session, email: str) -> Usuario:
    """Busca por email al usuario que acaba de registrarse."""
    return db_session.scalar(select(Usuario).where(Usuario.email == email))


def test_registro_de_cliente_devuelve_201(
    client_with_db: TestClient,
    db_session: Session,
) -> None:
    """Devuelve los datos publicos del cliente registrado."""
    response = client_with_db.post(
        "/registro",
        json={"email": "ana@example.com", "password": "secreto123", "rol": "cliente"},
    )

    assert response.status_code == 201
    body = response.json()
    user = get_user(db_session, "ana@example.com")
    assert body == {
        "id": user.id,
        "email": "ana@example.com",
        "rol": "cliente",
        "activo": True,
    }
    assert "password_hash" not in body


def test_registro_de_profesional_devuelve_201(client_with_db: TestClient) -> None:
    """Acepta el rol profesional."""
    response = client_with_db.post(
        "/registro",
        json={"email": "pro@example.com", "password": "secreto123", "rol": "profesional"},
    )

    assert response.status_code == 201
    assert response.json()["rol"] == "profesional"


def test_registro_guarda_el_hash_y_no_la_contrasena(
    client_with_db: TestClient,
    db_session: Session,
) -> None:
    """Guarda el hash bcrypt, nunca el texto plano."""
    client_with_db.post(
        "/registro",
        json={"email": "ana@example.com", "password": "secreto123", "rol": "cliente"},
    )

    user = get_user(db_session, "ana@example.com")

    assert user is not None
    assert user.password_hash != "secreto123"
    assert user.password_hash.startswith("$2")


def test_registro_con_email_repetido_devuelve_409(client_with_db: TestClient) -> None:
    """Un email ya usado no crea otra cuenta."""
    payload = {"email": "ana@example.com", "password": "secreto123", "rol": "cliente"}
    client_with_db.post("/registro", json=payload)

    response = client_with_db.post("/registro", json=payload)

    assert response.status_code == 409
    assert response.json() == {"detail": "El email ya está registrado"}


def test_registro_con_rol_administrador_devuelve_422(client_with_db: TestClient) -> None:
    """El registro publico no acepta el rol administrador."""
    response = client_with_db.post(
        "/registro",
        json={"email": "admin@example.com", "password": "secreto123", "rol": "administrador"},
    )

    assert response.status_code == 422


def test_registro_con_password_corta_devuelve_422(client_with_db: TestClient) -> None:
    """Rechaza contrasenas de menos de 8 caracteres."""
    response = client_with_db.post(
        "/registro",
        json={"email": "ana@example.com", "password": "corta", "rol": "cliente"},
    )

    assert response.status_code == 422
