"""Pruebas de RF-10: listado y detalle de solicitudes propias (tarea 4.12).

Usan la base de pruebas aislada (TEST_DATABASE_URL). La autenticacion se
simula con client_as (tarea 2.8).
"""

from __future__ import annotations

from collections.abc import Callable
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Categoria, PerfilProfesional, Servicio, Solicitud, Usuario
from app.services.solicitudes import (
    listar_solicitudes_propias,
    obtener_solicitud_propia,
)
from tests.conftest import SimulatedUser


def crear_usuario(db: Session, rol: str) -> Usuario:
    """Crea un usuario de prueba con email unico."""
    usuario = Usuario(
        email=f"{rol}-{uuid4().hex[:8]}@test.ofixia.invalid",
        password_hash="hash-de-prueba",
        rol=rol,
        activo=True,
    )
    db.add(usuario)
    db.flush()
    return usuario


def crear_servicio_de(db: Session, profesional: Usuario) -> Servicio:
    """Crea un perfil y un servicio activo para el profesional indicado."""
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


def crear_solicitud(db: Session, cliente: Usuario, servicio: Servicio) -> Solicitud:
    """Crea una solicitud pendiente directamente en la base."""
    solicitud = Solicitud(
        cliente_id=cliente.id,
        servicio_id=servicio.id,
        mensaje="Necesito un presupuesto",
        estado="pendiente",
    )
    db.add(solicitud)
    db.flush()
    return solicitud


def como(
    client_as: Callable[..., TestClient],
    usuario: Usuario,
) -> TestClient:
    """Simula la sesion del usuario indicado y devuelve el cliente."""
    return client_as(
        usuario.rol,
        SimulatedUser(id=usuario.id, email=usuario.email, rol=usuario.rol),
    )


def test_cliente_lista_solo_sus_solicitudes(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """El cliente recibe solo las solicitudes que creo, mas recientes primero."""
    profesional = crear_usuario(db_session, "profesional")
    servicio = crear_servicio_de(db_session, profesional)
    cliente = crear_usuario(db_session, "cliente")
    otro_cliente = crear_usuario(db_session, "cliente")
    primera = crear_solicitud(db_session, cliente, servicio)
    segunda = crear_solicitud(db_session, cliente, servicio)
    crear_solicitud(db_session, otro_cliente, servicio)

    response = como(client_as, cliente).get("/solicitudes")

    assert response.status_code == 200
    ids = [item["id"] for item in response.json()]
    assert ids == [segunda.id, primera.id]


def test_cliente_sin_solicitudes_recibe_lista_vacia(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Un cliente sin solicitudes recibe una lista vacia, no un error."""
    cliente = crear_usuario(db_session, "cliente")

    response = como(client_as, cliente).get("/solicitudes")

    assert response.status_code == 200
    assert response.json() == []


def test_profesional_lista_solo_las_recibidas(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """El profesional ve las solicitudes de sus servicios y no las ajenas."""
    profesional = crear_usuario(db_session, "profesional")
    otro_profesional = crear_usuario(db_session, "profesional")
    servicio_propio = crear_servicio_de(db_session, profesional)
    servicio_ajeno = crear_servicio_de(db_session, otro_profesional)
    cliente = crear_usuario(db_session, "cliente")
    recibida = crear_solicitud(db_session, cliente, servicio_propio)
    crear_solicitud(db_session, cliente, servicio_ajeno)

    response = como(client_as, profesional).get("/solicitudes")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [recibida.id]


def test_cliente_ve_detalle_de_su_solicitud(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """El cliente puede consultar el detalle de una solicitud propia."""
    profesional = crear_usuario(db_session, "profesional")
    servicio = crear_servicio_de(db_session, profesional)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente, servicio)

    response = como(client_as, cliente).get(f"/solicitudes/{solicitud.id}")

    assert response.status_code == 200
    assert response.json()["id"] == solicitud.id
    assert response.json()["mensaje"] == solicitud.mensaje


def test_profesional_ve_detalle_de_solicitud_recibida(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """El profesional puede consultar el detalle de una solicitud recibida."""
    profesional = crear_usuario(db_session, "profesional")
    servicio = crear_servicio_de(db_session, profesional)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente, servicio)

    response = como(client_as, profesional).get(f"/solicitudes/{solicitud.id}")

    assert response.status_code == 200
    assert response.json()["id"] == solicitud.id


def test_cliente_no_ve_detalle_ajeno_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Una solicitud de otro cliente responde 404, sin revelar que existe."""
    profesional = crear_usuario(db_session, "profesional")
    servicio = crear_servicio_de(db_session, profesional)
    cliente = crear_usuario(db_session, "cliente")
    otro_cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente, servicio)

    response = como(client_as, otro_cliente).get(f"/solicitudes/{solicitud.id}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Solicitud no encontrada"}


def test_profesional_no_ve_detalle_de_servicio_ajeno_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Un profesional no ve solicitudes recibidas en servicios de otro."""
    profesional = crear_usuario(db_session, "profesional")
    otro_profesional = crear_usuario(db_session, "profesional")
    servicio = crear_servicio_de(db_session, profesional)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente, servicio)

    response = como(client_as, otro_profesional).get(f"/solicitudes/{solicitud.id}")

    assert response.status_code == 404


def test_detalle_de_solicitud_inexistente_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Una solicitud que no existe responde 404."""
    cliente = crear_usuario(db_session, "cliente")

    response = como(client_as, cliente).get("/solicitudes/999999")

    assert response.status_code == 404


def test_listar_sin_token_devuelve_401(client: TestClient) -> None:
    """Listar solicitudes sin token responde 401."""
    response = client.get("/solicitudes")

    assert response.status_code == 401


def test_detalle_sin_token_devuelve_401(client: TestClient) -> None:
    """Consultar un detalle sin token responde 401."""
    response = client.get("/solicitudes/1")

    assert response.status_code == 401


def test_administrador_no_puede_listar_403(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Un administrador autenticado no puede listar solicitudes."""
    administrador = crear_usuario(db_session, "administrador")

    response = como(client_as, administrador).get("/solicitudes")

    assert response.status_code == 403
    assert response.json() == {"detail": "No tenés permisos para esta acción"}


def test_administrador_no_puede_ver_detalle_403(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Un administrador autenticado no puede ver el detalle de una solicitud."""
    administrador = crear_usuario(db_session, "administrador")

    response = como(client_as, administrador).get("/solicitudes/1")

    assert response.status_code == 403
    assert response.json() == {"detail": "No tenés permisos para esta acción"}


@pytest.mark.parametrize("rol", ["administrador", "desconocido"])
def test_servicio_listar_rechaza_rol_no_soportado(
    db_session: Session,
    rol: str,
) -> None:
    """El servicio no trata un rol distinto de cliente como profesional."""
    with pytest.raises(ValueError):
        listar_solicitudes_propias(db_session, usuario_id=1, rol=rol)


@pytest.mark.parametrize("rol", ["administrador", "desconocido"])
def test_servicio_detalle_rechaza_rol_no_soportado(
    db_session: Session,
    rol: str,
) -> None:
    """El servicio no trata un rol distinto de cliente como profesional."""
    with pytest.raises(ValueError):
        obtener_solicitud_propia(
            db_session,
            solicitud_id=1,
            usuario_id=1,
            rol=rol,
        )
