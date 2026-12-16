"""Pruebas de RF-06: solicitar presupuesto (tareas 3.11 y 4.7).

Usan la base de pruebas aislada (TEST_DATABASE_URL) y se omiten si no está
configurada. La autenticación se simula con client_as (tarea 2.8).
"""

from __future__ import annotations

from collections.abc import Callable
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Categoria, PerfilProfesional, Servicio, Usuario
from tests.conftest import SimulatedUser


def crear_usuario(db: Session, rol: str) -> Usuario:
    usuario = Usuario(
        email=f"{rol}-{uuid4().hex[:8]}@test.ofixia.invalid",
        password_hash="hash-de-prueba",
        rol=rol,
        activo=True,
    )
    db.add(usuario)
    db.flush()
    return usuario


def crear_servicio(db: Session, activo: bool = True) -> Servicio:
    profesional = crear_usuario(db, "profesional")
    perfil = PerfilProfesional(
        usuario_id=profesional.id, nombre="Profesional de prueba"
    )
    categoria = Categoria(nombre=f"Categoria {uuid4().hex[:8]}", activa=True)
    db.add_all([perfil, categoria])
    db.flush()
    servicio = Servicio(
        perfil_id=perfil.id,
        categoria_id=categoria.id,
        titulo="Instalación eléctrica",
        descripcion="Servicio de prueba",
        activo=activo,
    )
    db.add(servicio)
    db.flush()
    return servicio


def como_cliente(db: Session, client_as: Callable[..., TestClient]) -> Usuario:
    cliente = crear_usuario(db, "cliente")
    client_as(
        "cliente", SimulatedUser(id=cliente.id, email=cliente.email, rol="cliente")
    )
    return cliente


def test_cliente_crea_solicitud_pendiente(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = como_cliente(db_session, client_as)

    response = client_with_db.post(
        "/solicitudes",
        json={"servicio_id": servicio.id, "mensaje": "Necesito un presupuesto"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["estado"] == "pendiente"
    assert body["cliente_id"] == cliente.id
    assert body["servicio_id"] == servicio.id
    assert body["monto_presupuesto"] is None


def test_servicio_inactivo_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session, activo=False)
    como_cliente(db_session, client_as)

    response = client_with_db.post(
        "/solicitudes", json={"servicio_id": servicio.id, "mensaje": "Hola"}
    )

    assert response.status_code == 404


def test_servicio_inexistente_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    como_cliente(db_session, client_as)

    response = client_with_db.post(
        "/solicitudes", json={"servicio_id": 999999, "mensaje": "Hola"}
    )

    assert response.status_code == 404


def test_profesional_no_puede_solicitar_403(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    client_as("profesional")

    response = client_with_db.post(
        "/solicitudes", json={"servicio_id": servicio.id, "mensaje": "Hola"}
    )

    assert response.status_code == 403


def test_no_se_puede_enviar_estado_en_el_cuerpo(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    como_cliente(db_session, client_as)

    response = client_with_db.post(
        "/solicitudes",
        json={"servicio_id": servicio.id, "mensaje": "Hola", "estado": "aceptada"},
    )

    assert response.status_code == 422


def test_sin_token_devuelve_401(client: TestClient) -> None:
    response = client.post("/solicitudes", json={"servicio_id": 1, "mensaje": "Hola"})
    assert response.status_code == 401
