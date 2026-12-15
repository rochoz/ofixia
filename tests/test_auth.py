"""Pruebas de integracion de registro y login.

Usan los fixtures de tests/conftest.py: client_with_db y db_session.
"""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.rate_limit import limiter
from app.core.security import decode_access_token
from app.models.usuario import Usuario


@pytest.fixture(autouse=True)
def disable_rate_limit() -> Generator[None, None, None]:
    """Desactiva el limiter salvo en las pruebas de 429."""
    limiter.reset()
    limiter.enabled = False
    yield
    limiter.reset()
    limiter.enabled = True


def get_user(db_session: Session, email: str) -> Usuario:
    """Busca por email al usuario que acaba de registrarse."""
    return db_session.scalar(select(Usuario).where(Usuario.email == email))


def register_client(
    client_with_db: TestClient,
    email: str = "ana@example.com",
) -> None:
    """Crea un cliente a traves del endpoint de registro."""
    client_with_db.post(
        "/registro",
        json={"email": email, "password": "secreto123", "rol": "cliente"},
    )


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


def test_login_valido_devuelve_un_token_decodificable(
    client_with_db: TestClient,
    db_session: Session,
) -> None:
    """Las credenciales validas devuelven un token con id y rol."""
    register_client(client_with_db)
    user = get_user(db_session, "ana@example.com")

    response = client_with_db.post(
        "/login",
        json={"email": "ana@example.com", "password": "secreto123"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    claims = decode_access_token(body["access_token"])
    assert claims["sub"] == str(user.id)
    assert claims["rol"] == "cliente"


def test_login_con_password_incorrecta_devuelve_401(client_with_db: TestClient) -> None:
    """Una contrasena incorrecta no revela si el email existe."""
    register_client(client_with_db)

    response = client_with_db.post(
        "/login",
        json={"email": "ana@example.com", "password": "otra-clave"},
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Credenciales inválidas"}


def test_login_con_email_inexistente_devuelve_401(client_with_db: TestClient) -> None:
    """Un email desconocido recibe el mismo 401 que una mala contrasena."""
    response = client_with_db.post(
        "/login",
        json={"email": "nadie@example.com", "password": "secreto123"},
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Credenciales inválidas"}


def test_login_de_usuario_inactivo_devuelve_403(
    client_with_db: TestClient,
    db_session: Session,
) -> None:
    """Credenciales correctas en una cuenta desactivada dan 403."""
    register_client(client_with_db)
    user = get_user(db_session, "ana@example.com")
    user.activo = False
    db_session.commit()

    response = client_with_db.post(
        "/login",
        json={"email": "ana@example.com", "password": "secreto123"},
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "Usuario inactivo"}


def test_login_ignora_mayusculas_en_el_email(client_with_db: TestClient) -> None:
    """El login normaliza el email igual que el registro."""
    register_client(client_with_db)

    response = client_with_db.post(
        "/login",
        json={"email": "ANA@Example.com", "password": "secreto123"},
    )

    assert response.status_code == 200


def test_login_responde_429_al_superar_el_limite(client_with_db: TestClient) -> None:
    """El sexto intento de login en el mismo minuto recibe 429."""
    limiter.reset()
    limiter.enabled = True

    responses = [
        client_with_db.post(
            "/login",
            json={"email": "nadie@example.com", "password": "secreto123"},
        )
        for _ in range(6)
    ]

    assert [response.status_code for response in responses[:5]] == [401] * 5
    assert responses[5].status_code == 429
    assert responses[5].json() == {
        "detail": "Demasiados intentos. Probá de nuevo más tarde"
    }


def test_registro_responde_429_al_superar_el_limite(
    client_with_db: TestClient,
) -> None:
    """El cuarto registro en la misma hora recibe 429."""
    limiter.reset()
    limiter.enabled = True

    for number in range(3):
        response = client_with_db.post(
            "/registro",
            json={
                "email": f"ana{number}@example.com",
                "password": "secreto123",
                "rol": "cliente",
            },
        )
        assert response.status_code == 201

    response = client_with_db.post(
        "/registro",
        json={
            "email": "ana3@example.com",
            "password": "secreto123",
            "rol": "cliente",
        },
    )

    assert response.status_code == 429
    assert response.json() == {
        "detail": "Demasiados intentos. Probá de nuevo más tarde"
    }
