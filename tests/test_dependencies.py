"""Pruebas de las dependencias de autenticacion y autorizacion.

Usan una app minima para no depender de rutas de otros modulos.
"""

from collections.abc import Generator
from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_role
from app.core.security import create_access_token, hash_password
from app.db.session import get_db
from app.models.usuario import Usuario

protected_app = FastAPI()


@protected_app.get("/protegida")
def protected_route(
    user: Annotated[Usuario, Depends(get_current_user)],
) -> dict[str, object]:
    """Ruta de prueba que exige autenticacion."""
    return {"id": user.id, "rol": user.rol}


@protected_app.get("/solo-admin")
def admin_route(
    user: Annotated[Usuario, Depends(require_role("administrador"))],
) -> dict[str, object]:
    """Ruta de prueba que exige el rol administrador."""
    return {"id": user.id}


@pytest.fixture()
def api(db_session: Session) -> Generator[TestClient, None, None]:
    """Cliente de la app de prueba con la sesion aislada del conftest."""
    protected_app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(protected_app) as client:
        yield client
    protected_app.dependency_overrides.clear()


def create_user(
    db_session: Session,
    email: str,
    rol: str,
    activo: bool = True,
) -> Usuario:
    """Crea un usuario directamente en la base de prueba."""
    user = Usuario(
        email=email,
        password_hash=hash_password("secreto123"),
        rol=rol,
        activo=activo,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def test_sin_token_responde_401(api: TestClient) -> None:
    """Falta el header Authorization y se responde 401, no 403."""
    response = api.get("/protegida")

    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


def test_token_invalido_responde_401(api: TestClient) -> None:
    """Un token malformado es rechazado."""
    response = api.get("/protegida", headers={"Authorization": "Bearer no-es-un-token"})

    assert response.status_code == 401


def test_token_valido_devuelve_el_usuario(
    api: TestClient,
    db_session: Session,
) -> None:
    """Un token firmado de un usuario activo permite el acceso."""
    user = create_user(db_session, "ana@example.com", "cliente")
    token = create_access_token(user.id, user.rol)

    response = api.get("/protegida", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json() == {"id": user.id, "rol": "cliente"}


def test_token_de_usuario_inactivo_responde_401(
    api: TestClient,
    db_session: Session,
) -> None:
    """Un token valido deja de servir cuando la cuenta se desactiva."""
    user = create_user(db_session, "ana@example.com", "cliente", activo=False)
    token = create_access_token(user.id, user.rol)

    response = api.get("/protegida", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401


def test_token_de_usuario_inexistente_responde_401(api: TestClient) -> None:
    """Un token firmado con un id que no existe es rechazado."""
    token = create_access_token(9999, "cliente")

    response = api.get("/protegida", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401


def test_rol_incorrecto_responde_403(
    api: TestClient,
    db_session: Session,
) -> None:
    """Un cliente no puede entrar a una ruta de administrador."""
    user = create_user(db_session, "ana@example.com", "cliente")
    token = create_access_token(user.id, user.rol)

    response = api.get("/solo-admin", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 403
    assert response.json() == {"detail": "No tenés permisos para esta acción"}


def test_rol_correcto_permite_el_acceso(
    api: TestClient,
    db_session: Session,
) -> None:
    """Un administrador activo puede entrar a su ruta."""
    user = create_user(db_session, "admin@example.com", "administrador")
    token = create_access_token(user.id, user.rol)

    response = api.get("/solo-admin", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json() == {"id": user.id}
