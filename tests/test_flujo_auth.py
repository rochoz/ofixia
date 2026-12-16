"""Prueba del flujo corto con tokens reales (tarea 4.3, H3).

Recorre registro -> login -> ruta protegida -> rol incorrecto usando el JWT
real de POST /login y las dependencias reales de app.core.dependencies.
"""

from __future__ import annotations

from collections.abc import Generator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.rate_limit import limiter
from app.models import Categoria, PerfilProfesional, Servicio, Usuario


@pytest.fixture(autouse=True)
def reset_limiter() -> Generator[None, None, None]:
    """Empieza cada prueba con el limiter limpio."""
    limiter.reset()
    yield
    limiter.reset()


def crear_servicio_activo(db: Session) -> Servicio:
    """Crea un profesional, su perfil, una categoria y un servicio activo."""
    profesional = Usuario(
        email=f"profesional-{uuid4().hex[:8]}@test.ofixia.invalid",
        password_hash="hash-de-prueba",
        rol="profesional",
        activo=True,
    )
    db.add(profesional)
    db.flush()
    perfil = PerfilProfesional(
        usuario_id=profesional.id, nombre="Profesional de prueba"
    )
    categoria = Categoria(nombre=f"Categoria {uuid4().hex[:8]}", activa=True)
    db.add_all([perfil, categoria])
    db.flush()
    servicio = Servicio(
        perfil_id=perfil.id,
        categoria_id=categoria.id,
        titulo="Instalacion electrica",
        descripcion="Servicio de prueba",
        activo=True,
    )
    db.add(servicio)
    db.flush()
    return servicio


def registrar_y_loguear(client: TestClient, email: str, rol: str) -> str:
    """Registra un usuario y devuelve el token real emitido por POST /login."""
    registro = client.post(
        "/registro",
        json={"email": email, "password": "secreto123", "rol": rol},
    )
    assert registro.status_code == 201

    login = client.post(
        "/login",
        json={"email": email, "password": "secreto123"},
    )
    assert login.status_code == 200
    return login.json()["access_token"]


def test_flujo_corto_con_tokens_reales(
    client_with_db: TestClient,
    db_session: Session,
) -> None:
    """Registro, login, ruta protegida y rol incorrecto con JWT real."""
    servicio = crear_servicio_activo(db_session)
    token = registrar_y_loguear(client_with_db, "cliente@example.com", "cliente")
    headers = {"Authorization": f"Bearer {token}"}

    # Ruta protegida: cualquier usuario autenticado lista categorias.
    categorias = client_with_db.get("/categorias", headers=headers)
    assert categorias.status_code == 200

    # Ruta protegida con el rol permitido: el cliente crea su solicitud.
    solicitud = client_with_db.post(
        "/solicitudes",
        json={"servicio_id": servicio.id, "mensaje": "Necesito un presupuesto"},
        headers=headers,
    )
    assert solicitud.status_code == 201

    # Rol incorrecto: un cliente no puede crear categorias.
    prohibido = client_with_db.post(
        "/categorias",
        json={"nombre": "Categoria nueva"},
        headers=headers,
    )
    assert prohibido.status_code == 403


def test_profesional_no_puede_crear_solicitud_403(
    client_with_db: TestClient,
    db_session: Session,
) -> None:
    """Un profesional con token real recibe 403 al intentar crear una solicitud."""
    servicio = crear_servicio_activo(db_session)
    token = registrar_y_loguear(
        client_with_db, "profesional@example.com", "profesional"
    )

    response = client_with_db.post(
        "/solicitudes",
        json={"servicio_id": servicio.id, "mensaje": "Hola"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_ruta_protegida_sin_token_401(client_with_db: TestClient) -> None:
    """Una ruta protegida sin token responde 401."""
    response = client_with_db.get("/categorias")

    assert response.status_code == 401
