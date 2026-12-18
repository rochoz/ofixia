"""Pruebas de PATCH /usuarios/{id}/desactivar (tarea 4.13).

Usan la base de pruebas aislada configurada por TEST_DATABASE_URL. La mayoria
simula la autenticacion con client_as; la prueba integrada final usa JWT reales.
"""

from __future__ import annotations

from collections.abc import Callable, Generator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.rate_limit import limiter
from app.core.security import hash_password
from app.models import Usuario
from tests.conftest import SimulatedUser
from tests.models.conftest import crear_usuario

PASSWORD = "secreto123"
RESPONSE_KEYS = {"id", "email", "rol", "activo"}


@pytest.fixture(autouse=True)
def disable_rate_limit() -> Generator[None, None, None]:
    """Desactiva el limiter para la prueba integrada con /registro y /login."""
    limiter.reset()
    limiter.enabled = False
    yield
    limiter.reset()
    limiter.enabled = True


def _como_admin(
    client_as: Callable[..., TestClient],
    usuario: Usuario | None = None,
) -> TestClient:
    """Simula una sesion de administrador, opcionalmente inactivo."""
    if usuario is None:
        return client_as("administrador")
    return client_as(
        "administrador",
        SimulatedUser(
            id=usuario.id,
            email=usuario.email,
            rol="administrador",
            activo=usuario.activo,
        ),
    )


def test_desactivar_sin_token_devuelve_401(client: TestClient) -> None:
    """Sin credenciales responde 401 y pide Bearer."""
    response = client.patch("/usuarios/1/desactivar")

    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


@pytest.mark.parametrize("rol", ["cliente", "profesional"])
def test_desactivar_rol_no_administrador_devuelve_403(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    rol: str,
) -> None:
    """Solo el administrador desactiva usuarios; otro rol recibe 403."""
    objetivo = crear_usuario(db_session, rol="cliente")

    client_as(rol)
    response = client_with_db.patch(f"/usuarios/{objetivo.id}/desactivar")

    assert response.status_code == 403
    assert response.json() == {"detail": "No tenés permisos para esta acción"}
    persistido = db_session.get(Usuario, objetivo.id)
    assert persistido is not None
    assert persistido.activo is True


def test_desactivar_admin_inactivo_devuelve_401(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Un token de administrador desactivado ya no autentica."""
    admin = crear_usuario(db_session, rol="administrador", activo=False)
    objetivo = crear_usuario(db_session, rol="cliente")

    _como_admin(client_as, admin)
    response = client_with_db.patch(f"/usuarios/{objetivo.id}/desactivar")

    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"
    persistido = db_session.get(Usuario, objetivo.id)
    assert persistido is not None
    assert persistido.activo is True


def test_desactivar_admin_desactiva_usuario(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """El administrador desactiva la cuenta y persiste activo = False."""
    admin = crear_usuario(db_session, rol="administrador")
    objetivo = crear_usuario(db_session, rol="cliente")

    _como_admin(client_as, admin)
    response = client_with_db.patch(f"/usuarios/{objetivo.id}/desactivar")

    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == RESPONSE_KEYS
    assert body == {
        "id": objetivo.id,
        "email": objetivo.email,
        "rol": "cliente",
        "activo": False,
    }
    assert "password_hash" not in body

    db_session.expire_all()
    persistido = db_session.get(Usuario, objetivo.id)
    assert persistido is not None
    assert persistido.activo is False


def test_desactivar_dos_veces_es_idempotente(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Desactivar un usuario ya inactivo responde 200 otra vez."""
    objetivo = crear_usuario(db_session, rol="cliente")

    client_as("administrador")
    primera = client_with_db.patch(f"/usuarios/{objetivo.id}/desactivar")
    segunda = client_with_db.patch(f"/usuarios/{objetivo.id}/desactivar")

    assert primera.status_code == 200
    assert primera.json()["activo"] is False
    assert segunda.status_code == 200
    assert segunda.json()["activo"] is False

    db_session.expire_all()
    persistido = db_session.get(Usuario, objetivo.id)
    assert persistido is not None
    assert persistido.activo is False


def test_desactivar_usuario_inexistente_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
) -> None:
    """Un usuario inexistente responde 404."""
    client_as("administrador")
    response = client_with_db.patch("/usuarios/999999/desactivar")

    assert response.status_code == 404
    assert response.json() == {"detail": "Usuario no encontrado"}


def test_desactivar_cuenta_rechaza_login_y_jwt_previo(
    client_with_db: TestClient,
    db_session: Session,
) -> None:
    """Prueba integrada: tras desactivar, fallan el login y el JWT anterior."""
    admin_email = f"admin-{uuid4().hex[:8]}@example.com"
    admin = Usuario(
        email=admin_email,
        password_hash=hash_password(PASSWORD),
        rol="administrador",
        activo=True,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)

    cliente_email = f"cliente-{uuid4().hex[:8]}@example.com"
    registro = client_with_db.post(
        "/registro",
        json={"email": cliente_email, "password": PASSWORD, "rol": "cliente"},
    )
    assert registro.status_code == 201
    cliente_id = registro.json()["id"]

    login_cliente = client_with_db.post(
        "/login",
        json={"email": cliente_email, "password": PASSWORD},
    )
    assert login_cliente.status_code == 200
    token_cliente = login_cliente.json()["access_token"]

    headers_cliente = {"Authorization": f"Bearer {token_cliente}"}
    antes = client_with_db.get("/categorias", headers=headers_cliente)
    assert antes.status_code == 200

    login_admin = client_with_db.post(
        "/login",
        json={"email": admin_email, "password": PASSWORD},
    )
    assert login_admin.status_code == 200
    token_admin = login_admin.json()["access_token"]

    desactivacion = client_with_db.patch(
        f"/usuarios/{cliente_id}/desactivar",
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert desactivacion.status_code == 200
    assert desactivacion.json()["activo"] is False

    despues = client_with_db.get("/categorias", headers=headers_cliente)
    assert despues.status_code == 401
    assert despues.headers.get("www-authenticate") == "Bearer"

    relogin = client_with_db.post(
        "/login",
        json={"email": cliente_email, "password": PASSWORD},
    )
    assert relogin.status_code == 403
    assert relogin.json() == {"detail": "Usuario inactivo"}

    db_session.expire_all()
    persistido = db_session.get(Usuario, cliente_id)
    assert persistido is not None
    assert persistido.activo is False
