"""Prueba del flujo corto con tokens reales (tarea 4.3, H3).

Recorre el circuito completo con endpoints y JWT reales:
registro de profesional -> login -> perfil -> servicio -> registro de cliente
-> login -> solicitud. No usa client_as ni escribe usuarios a mano.
"""

from __future__ import annotations

from collections.abc import Generator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.rate_limit import limiter
from app.models import Categoria, Solicitud

PASSWORD = "secreto123"


@pytest.fixture(autouse=True)
def aislar_limiter() -> Generator[None, None, None]:
    """Deja el limiter limpio y habilitado alrededor de cada prueba."""
    limiter.reset()
    limiter.enabled = True
    try:
        yield
    finally:
        limiter.reset()
        limiter.enabled = True


def crear_categoria(db: Session) -> Categoria:
    """Crea una categoria activa para poder publicar el servicio."""
    categoria = Categoria(nombre=f"Categoria {uuid4().hex[:8]}", activa=True)
    db.add(categoria)
    db.flush()
    return categoria


def registrar(client: TestClient, email: str, rol: str) -> dict[str, object]:
    """Registra un usuario por POST /registro y valida su respuesta."""
    response = client.post(
        "/registro",
        json={"email": email, "password": PASSWORD, "rol": rol},
    )

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["id"], int)
    assert body["email"] == email
    assert body["rol"] == rol
    assert body["activo"] is True
    return body


def iniciar_sesion(client: TestClient, email: str) -> str:
    """Hace login por POST /login y devuelve el JWT real."""
    response = client.post(
        "/login",
        json={"email": email, "password": PASSWORD},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str)
    assert body["access_token"]
    return body["access_token"]


def con_token(token: str) -> dict[str, str]:
    """Arma el header Authorization con el token indicado."""
    return {"Authorization": f"Bearer {token}"}


def test_flujo_corto_con_tokens_reales(
    client_with_db: TestClient,
    db_session: Session,
) -> None:
    """Registro, login, perfil, servicio y solicitud con JWT reales."""
    categoria = crear_categoria(db_session)

    email_profesional = f"profesional-{uuid4().hex[:8]}@example.com"
    registrar(client_with_db, email_profesional, "profesional")
    token_profesional = iniciar_sesion(client_with_db, email_profesional)

    perfil = client_with_db.post(
        "/perfiles",
        json={"nombre": "Profesional de prueba", "localidad": "Posadas"},
        headers=con_token(token_profesional),
    )
    assert perfil.status_code == 201
    cuerpo_perfil = perfil.json()
    assert isinstance(cuerpo_perfil["id"], int)
    assert cuerpo_perfil["nombre"] == "Profesional de prueba"
    assert cuerpo_perfil["localidad"] == "Posadas"
    assert cuerpo_perfil["presentacion"] is None
    assert cuerpo_perfil["telefono"] is None

    servicio = client_with_db.post(
        "/servicios",
        json={
            "titulo": "Instalacion electrica",
            "descripcion": "Cambio de tablero y tomacorrientes",
            "categoria_id": categoria.id,
        },
        headers=con_token(token_profesional),
    )
    assert servicio.status_code == 201
    cuerpo_servicio = servicio.json()
    assert isinstance(cuerpo_servicio["id"], int)
    assert cuerpo_servicio["categoria_id"] == categoria.id
    assert cuerpo_servicio["titulo"] == "Instalacion electrica"
    assert cuerpo_servicio["descripcion"] == "Cambio de tablero y tomacorrientes"
    assert cuerpo_servicio["condiciones"] is None
    assert cuerpo_servicio["activo"] is True

    email_cliente = f"cliente-{uuid4().hex[:8]}@example.com"
    registro_cliente = registrar(client_with_db, email_cliente, "cliente")
    token_cliente = iniciar_sesion(client_with_db, email_cliente)

    solicitud = client_with_db.post(
        "/solicitudes",
        json={
            "servicio_id": cuerpo_servicio["id"],
            "mensaje": "Necesito un presupuesto",
        },
        headers=con_token(token_cliente),
    )
    assert solicitud.status_code == 201
    cuerpo_solicitud = solicitud.json()
    assert isinstance(cuerpo_solicitud["id"], int)
    assert cuerpo_solicitud["cliente_id"] == registro_cliente["id"]
    assert cuerpo_solicitud["servicio_id"] == cuerpo_servicio["id"]
    assert cuerpo_solicitud["mensaje"] == "Necesito un presupuesto"
    assert cuerpo_solicitud["monto_presupuesto"] is None
    assert cuerpo_solicitud["fecha_reunion"] is None
    assert cuerpo_solicitud["estado"] == "pendiente"


def test_profesional_no_puede_crear_solicitud_403(
    client_with_db: TestClient,
    db_session: Session,
) -> None:
    """Un profesional con token real recibe 403 y no crea la solicitud."""
    categoria = crear_categoria(db_session)

    email_profesional = f"profesional-{uuid4().hex[:8]}@example.com"
    registrar(client_with_db, email_profesional, "profesional")
    token = iniciar_sesion(client_with_db, email_profesional)

    perfil = client_with_db.post(
        "/perfiles",
        json={"nombre": "Profesional de prueba"},
        headers=con_token(token),
    )
    assert perfil.status_code == 201

    servicio = client_with_db.post(
        "/servicios",
        json={
            "titulo": "Servicio de prueba",
            "descripcion": "Descripcion de prueba",
            "categoria_id": categoria.id,
        },
        headers=con_token(token),
    )
    assert servicio.status_code == 201
    servicio_id = servicio.json()["id"]

    response = client_with_db.post(
        "/solicitudes",
        json={"servicio_id": servicio_id, "mensaje": "Hola"},
        headers=con_token(token),
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "No tenés permisos para esta acción"}
    creadas = db_session.scalars(
        select(Solicitud).where(Solicitud.servicio_id == servicio_id)
    ).all()
    assert creadas == []


def test_ruta_protegida_sin_token_401(client_with_db: TestClient) -> None:
    """Una ruta protegida sin token responde 401 y pide Bearer."""
    response = client_with_db.get("/solicitudes")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
