"""Pruebas de RF-06: solicitar presupuesto (tareas 3.11 y 4.7).

Usan la base de pruebas aislada (TEST_DATABASE_URL) y se omiten si no está
configurada. La autenticación se simula con client_as (tarea 2.8).
"""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Categoria, PerfilProfesional, Servicio, Solicitud, Usuario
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

def crear_solicitud(
    db: Session,
    *,
    cliente: Usuario,
    servicio: Servicio,
    estado: str = "pendiente",
    mensaje: str = "Necesito un presupuesto",
) -> Solicitud:
    solicitud = Solicitud(
        cliente_id=cliente.id,
        servicio_id=servicio.id,
        mensaje=mensaje,
        estado=estado,
    )
    db.add(solicitud)
    db.flush()
    return solicitud

def como_profesional_dueno(
    servicio: Servicio, client_as: Callable[..., TestClient]
) -> Usuario:
    profesional = servicio.perfil.usuario
    client_as(
        "profesional",
        SimulatedUser(
            id=profesional.id,
            email=profesional.email,
            rol="profesional",
        ),
    )
    return profesional

# ---------------------------------------------------------------------------
# RF-07: responder solicitud con presupuesto
# ---------------------------------------------------------------------------

def test_profesional_presupuesta_solicitud_pendiente(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente=cliente, servicio=servicio)
    como_profesional_dueno(servicio, client_as)
    response = client_with_db.patch(
        f"/solicitudes/{solicitud.id}/presupuesto",
        json={"monto_presupuesto": "150000.00", "fecha_reunion": "2026-12-20T15:00:00-03:00"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == solicitud.id
    assert body["estado"] == "presupuestada"
    assert Decimal(body["monto_presupuesto"]) == Decimal("150000.00")
    assert body["fecha_reunion"] is not None
    assert body["cliente_id"] == cliente.id
    assert body["servicio_id"] == servicio.id
    db_session.refresh(solicitud)
    assert solicitud.estado == "presupuestada"
    assert solicitud.monto_presupuesto == Decimal("150000.00")
    assert solicitud.fecha_reunion is not None

def test_presupuesto_sin_fecha_reunion(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente=cliente, servicio=servicio)
    como_profesional_dueno(servicio, client_as)
    response = client_with_db.patch(
        f"/solicitudes/{solicitud.id}/presupuesto",
        json={"monto_presupuesto": "100.50"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["estado"] == "presupuestada"
    assert Decimal(body["monto_presupuesto"]) == Decimal("100.50")
    assert body["fecha_reunion"] is None
    db_session.refresh(solicitud)
    assert solicitud.fecha_reunion is None

def test_presupuesto_con_fecha_reunion_null(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente=cliente, servicio=servicio)
    como_profesional_dueno(servicio, client_as)
    response = client_with_db.patch(
        f"/solicitudes/{solicitud.id}/presupuesto",
        json={"monto_presupuesto": "100.00", "fecha_reunion": None},
    )
    assert response.status_code == 200
    assert response.json()["fecha_reunion"] is None
    db_session.refresh(solicitud)
    assert solicitud.fecha_reunion is None

def test_presupuesto_sin_token_devuelve_401(client: TestClient) -> None:
    response = client.patch(
        "/solicitudes/1/presupuesto",
        json={"monto_presupuesto": "100.00"},
    )
    assert response.status_code == 401

def test_presupuesto_con_rol_cliente_devuelve_403(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente=cliente, servicio=servicio)
    client_as("cliente", SimulatedUser(id=cliente.id, email=cliente.email, rol="cliente"))
    response = client_with_db.patch(
        f"/solicitudes/{solicitud.id}/presupuesto",
        json={"monto_presupuesto": "100.00"},
    )
    assert response.status_code == 403

def test_presupuesto_profesional_ajeno_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente=cliente, servicio=servicio)
    # otro profesional autenticado
    client_as("profesional")
    response = client_with_db.patch(
        f"/solicitudes/{solicitud.id}/presupuesto",
        json={"monto_presupuesto": "100.00"},
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Solicitud no encontrada"}

def test_presupuesto_solicitud_inexistente_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    client_as("profesional")
    response = client_with_db.patch(
        "/solicitudes/999999/presupuesto",
        json={"monto_presupuesto": "100.00"},
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Solicitud no encontrada"}

def test_presupuesto_solicitud_no_pendiente_devuelve_409(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente=cliente, servicio=servicio, estado="aceptada")
    como_profesional_dueno(servicio, client_as)
    response = client_with_db.patch(
        f"/solicitudes/{solicitud.id}/presupuesto",
        json={"monto_presupuesto": "100.00"},
    )
    assert response.status_code == 409

def test_presupuesto_monto_cero_devuelve_422(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente=cliente, servicio=servicio)
    como_profesional_dueno(servicio, client_as)
    response = client_with_db.patch(
        f"/solicitudes/{solicitud.id}/presupuesto",
        json={"monto_presupuesto": "0"},
    )
    assert response.status_code == 422

def test_presupuesto_monto_negativo_devuelve_422(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente=cliente, servicio=servicio)
    como_profesional_dueno(servicio, client_as)
    response = client_with_db.patch(
        f"/solicitudes/{solicitud.id}/presupuesto",
        json={"monto_presupuesto": "-10.00"},
    )
    assert response.status_code == 422

def test_presupuesto_monto_mas_de_dos_decimales_devuelve_422(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente=cliente, servicio=servicio)
    como_profesional_dueno(servicio, client_as)
    response = client_with_db.patch(
        f"/solicitudes/{solicitud.id}/presupuesto",
        json={"monto_presupuesto": "100.999"},
    )
    assert response.status_code == 422

def test_presupuesto_monto_excede_precision_devuelve_422(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente=cliente, servicio=servicio)
    como_profesional_dueno(servicio, client_as)
    # 12 digits total, 2 decimals => max 9999999999.99 (10 integer digits)
    response = client_with_db.patch(
        f"/solicitudes/{solicitud.id}/presupuesto",
        json={"monto_presupuesto": "99999999999.99"},
    )
    assert response.status_code == 422

def test_presupuesto_campo_extra_devuelve_422(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente=cliente, servicio=servicio)
    como_profesional_dueno(servicio, client_as)
    response = client_with_db.patch(
        f"/solicitudes/{solicitud.id}/presupuesto",
        json={"monto_presupuesto": "100.00", "estado": "presupuestada"},
    )
    assert response.status_code == 422

def test_presupuesto_ya_presupuestada_devuelve_409(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Segundo intento sobre una solicitud ya presupuestada debe fallar."""
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente=cliente, servicio=servicio)
    como_profesional_dueno(servicio, client_as)
    payload = {"monto_presupuesto": "100.00"}
    first = client_with_db.patch(f"/solicitudes/{solicitud.id}/presupuesto", json=payload)
    assert first.status_code == 200
    second = client_with_db.patch(
        f"/solicitudes/{solicitud.id}/presupuesto",
        json={"monto_presupuesto": "200.00"},
    )
    assert second.status_code == 409
    db_session.refresh(solicitud)
    assert solicitud.estado == "presupuestada"
    assert solicitud.monto_presupuesto == Decimal("100.00")

def test_regresion_rf06_crear_solicitud_sigue_pendiente(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """RF-06 sigue funcionando después de agregar RF-07."""
    servicio = crear_servicio(db_session)
    cliente = como_cliente(db_session, client_as)
    response = client_with_db.post(
        "/solicitudes",
        json={"servicio_id": servicio.id, "mensaje": "Presupuesto por favor"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["estado"] == "pendiente"
    assert body["cliente_id"] == cliente.id
    assert body["monto_presupuesto"] is None
    assert body["fecha_reunion"] is None

# ---------------------------------------------------------------------------
# RF-08: aceptar, rechazar y finalizar solicitudes
# ---------------------------------------------------------------------------

def crear_solicitud_presupuestada(
    db: Session,
    *,
    cliente: Usuario,
    servicio: Servicio,
    monto: str = "100.00",
) -> Solicitud:
    solicitud = crear_solicitud(db, cliente=cliente, servicio=servicio, estado="pendiente")
    solicitud.estado = "presupuestada"
    solicitud.monto_presupuesto = Decimal(monto)
    db.flush()
    return solicitud


def crear_solicitud_aceptada(db: Session, *, cliente: Usuario, servicio: Servicio) -> Solicitud:
    solicitud = crear_solicitud_presupuestada(db, cliente=cliente, servicio=servicio)
    solicitud.estado = "aceptada"
    db.flush()
    return solicitud


def como_cliente_dueno(cliente: Usuario, client_as: Callable[..., TestClient]) -> None:
    client_as("cliente", SimulatedUser(id=cliente.id, email=cliente.email, rol="cliente"))


def test_cliente_acepta_solicitud_presupuestada(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud_presupuestada(db_session, cliente=cliente, servicio=servicio)
    como_cliente_dueno(cliente, client_as)

    response = client_with_db.patch(f"/solicitudes/{solicitud.id}/aceptar")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == solicitud.id
    assert body["estado"] == "aceptada"
    db_session.refresh(solicitud)
    assert solicitud.estado == "aceptada"


def test_cliente_rechaza_solicitud_presupuestada(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud_presupuestada(db_session, cliente=cliente, servicio=servicio)
    como_cliente_dueno(cliente, client_as)

    response = client_with_db.patch(f"/solicitudes/{solicitud.id}/rechazar")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == solicitud.id
    assert body["estado"] == "rechazada"
    db_session.refresh(solicitud)
    assert solicitud.estado == "rechazada"


def test_profesional_finaliza_solicitud_aceptada(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud_aceptada(db_session, cliente=cliente, servicio=servicio)
    como_profesional_dueno(servicio, client_as)

    response = client_with_db.patch(f"/solicitudes/{solicitud.id}/finalizar")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == solicitud.id
    assert body["estado"] == "finalizada"
    db_session.refresh(solicitud)
    assert solicitud.estado == "finalizada"


@pytest.mark.parametrize("path", ["aceptar", "rechazar"])
def test_rf08_cliente_sin_token_devuelve_401(client: TestClient, path: str) -> None:
    response = client.patch(f"/solicitudes/1/{path}")
    assert response.status_code == 401


def test_finalizar_sin_token_devuelve_401(client: TestClient) -> None:
    response = client.patch("/solicitudes/1/finalizar")
    assert response.status_code == 401


@pytest.mark.parametrize("path", ["aceptar", "rechazar"])
def test_rf08_cliente_rol_incorrecto_devuelve_403(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    path: str,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud_presupuestada(db_session, cliente=cliente, servicio=servicio)
    client_as("profesional")

    response = client_with_db.patch(f"/solicitudes/{solicitud.id}/{path}")

    assert response.status_code == 403


def test_finalizar_rol_incorrecto_devuelve_403(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud_aceptada(db_session, cliente=cliente, servicio=servicio)
    client_as("cliente", SimulatedUser(id=cliente.id, email=cliente.email, rol="cliente"))

    response = client_with_db.patch(f"/solicitudes/{solicitud.id}/finalizar")

    assert response.status_code == 403


@pytest.mark.parametrize("path", ["aceptar", "rechazar"])
def test_rf08_cliente_ajeno_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    path: str,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud_presupuestada(db_session, cliente=cliente, servicio=servicio)
    otro_cliente = crear_usuario(db_session, "cliente")
    como_cliente_dueno(otro_cliente, client_as)

    response = client_with_db.patch(f"/solicitudes/{solicitud.id}/{path}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Solicitud no encontrada"}


def test_finalizar_profesional_ajeno_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud_aceptada(db_session, cliente=cliente, servicio=servicio)
    client_as("profesional")  # otro profesional

    response = client_with_db.patch(f"/solicitudes/{solicitud.id}/finalizar")

    assert response.status_code == 404
    assert response.json() == {"detail": "Solicitud no encontrada"}


@pytest.mark.parametrize("path,rol", [("aceptar", "cliente"), ("rechazar", "cliente"), ("finalizar", "profesional")])
def test_rf08_inexistente_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    path: str,
    rol: str,
) -> None:
    client_as(rol)
    response = client_with_db.patch(f"/solicitudes/999999/{path}")
    assert response.status_code == 404
    assert response.json() == {"detail": "Solicitud no encontrada"}


@pytest.mark.parametrize(
    "path,estado,rol",
    [
        ("aceptar", "pendiente", "cliente"),
        ("rechazar", "pendiente", "cliente"),
        ("aceptar", "aceptada", "cliente"),
        ("rechazar", "aceptada", "cliente"),
        ("finalizar", "pendiente", "profesional"),
        ("finalizar", "presupuestada", "profesional"),
    ],
)
def test_rf08_estado_incompatible_devuelve_409(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    path: str,
    estado: str,
    rol: str,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente=cliente, servicio=servicio, estado=estado)
    if rol == "profesional":
        como_profesional_dueno(servicio, client_as)
    else:
        como_cliente_dueno(cliente, client_as)

    response = client_with_db.patch(f"/solicitudes/{solicitud.id}/{path}")

    assert response.status_code == 409
    db_session.expire_all()
    persisted = db_session.get(Solicitud, solicitud.id)
    assert persisted is not None
    assert persisted.estado == estado


@pytest.mark.parametrize("path", ["aceptar", "rechazar", "finalizar"])
def test_rf08_estados_terminales_devuelven_409(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    path: str,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    for estado in ("rechazada", "finalizada"):
        solicitud = crear_solicitud(db_session, cliente=cliente, servicio=servicio, estado=estado)
        if path == "finalizar":
            como_profesional_dueno(servicio, client_as)
        else:
            como_cliente_dueno(cliente, client_as)
        response = client_with_db.patch(f"/solicitudes/{solicitud.id}/{path}")
        assert response.status_code == 409
        db_session.expire_all()
        persisted = db_session.get(Solicitud, solicitud.id)
        assert persisted is not None
        assert persisted.estado == estado


@pytest.mark.parametrize("path", ["aceptar", "rechazar"])
def test_rf08_cliente_body_ignorado_no_cambia_contrato(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    path: str,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud_presupuestada(db_session, cliente=cliente, servicio=servicio)
    como_cliente_dueno(cliente, client_as)

    response = client_with_db.patch(
        f"/solicitudes/{solicitud.id}/{path}",
        json={"estado": "aceptada", "monto_presupuesto": "1.00"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["estado"] == ("aceptada" if path == "aceptar" else "rechazada")
    db_session.refresh(solicitud)
    assert solicitud.estado == body["estado"]
    assert solicitud.monto_presupuesto == Decimal("100.00")


def test_finalizar_body_ignorado_no_cambia_contrato(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud_aceptada(db_session, cliente=cliente, servicio=servicio)
    como_profesional_dueno(servicio, client_as)

    response = client_with_db.patch(
        f"/solicitudes/{solicitud.id}/finalizar",
        json={"estado": "presupuestada"},
    )

    assert response.status_code == 200
    assert response.json()["estado"] == "finalizada"
    db_session.refresh(solicitud)
    assert solicitud.estado == "finalizada"


def test_aceptar_persiste_estado_y_no_modifica_otros_campos(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud_presupuestada(db_session, cliente=cliente, servicio=servicio)
    original_monto = solicitud.monto_presupuesto
    original_mensaje = solicitud.mensaje
    como_cliente_dueno(cliente, client_as)

    response = client_with_db.patch(f"/solicitudes/{solicitud.id}/aceptar")

    assert response.status_code == 200
    db_session.refresh(solicitud)
    assert solicitud.estado == "aceptada"
    assert solicitud.monto_presupuesto == original_monto
    assert solicitud.mensaje == original_mensaje


def test_rechazar_persiste_estado_y_no_modifica_otros_campos(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud_presupuestada(db_session, cliente=cliente, servicio=servicio)
    original_monto = solicitud.monto_presupuesto
    como_cliente_dueno(cliente, client_as)

    response = client_with_db.patch(f"/solicitudes/{solicitud.id}/rechazar")

    assert response.status_code == 200
    db_session.refresh(solicitud)
    assert solicitud.estado == "rechazada"
    assert solicitud.monto_presupuesto == original_monto


def test_finalizar_persiste_estado_y_no_modifica_otros_campos(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud_aceptada(db_session, cliente=cliente, servicio=servicio)
    original_monto = solicitud.monto_presupuesto
    como_profesional_dueno(servicio, client_as)

    response = client_with_db.patch(f"/solicitudes/{solicitud.id}/finalizar")

    assert response.status_code == 200
    db_session.refresh(solicitud)
    assert solicitud.estado == "finalizada"
    assert solicitud.monto_presupuesto == original_monto


@pytest.mark.parametrize(
    "path,estado_inicial,estado_esperado,rol",
    [
        ("aceptar", "presupuestada", "presupuestada", "cliente"),
        ("rechazar", "presupuestada", "presupuestada", "cliente"),
        ("finalizar", "aceptada", "aceptada", "profesional"),
    ],
)
def test_rf08_rollback_en_error_de_persistencia(
    test_engine,
    monkeypatch,
    path: str,
    estado_inicial: str,
    estado_esperado: str,
    rol: str,
) -> None:
    """Si falla el commit, el estado persistido no debe cambiar (verificado en DB)."""
    from sqlalchemy.exc import SQLAlchemyError
    from sqlalchemy.orm import Session as SASession
    from app.core.dependencies import get_current_user
    from app.db.session import get_db
    from app.main import app
    from tests.conftest import SimulatedUser

    # Aislamiento: una transaccion externa revertida al final. Las sesiones usan
    # join_transaction_mode="create_savepoint", por lo que sus commit() solo
    # confirman savepoints y NUNCA la transaccion externa.
    connection = test_engine.connect()
    outer_tx = connection.begin()
    setup = SASession(bind=connection, join_transaction_mode="create_savepoint", autoflush=False)
    session = SASession(bind=connection, join_transaction_mode="create_savepoint", autoflush=False)
    had_get_db = get_db in app.dependency_overrides
    prev_get_db = app.dependency_overrides.get(get_db)
    had_user = get_current_user in app.dependency_overrides
    prev_user = app.dependency_overrides.get(get_current_user)
    try:
        servicio = crear_servicio(setup)
        cliente = crear_usuario(setup, "cliente")
        if estado_inicial == "aceptada":
            solicitud = crear_solicitud_aceptada(setup, cliente=cliente, servicio=servicio)
        else:
            solicitud = crear_solicitud_presupuestada(setup, cliente=cliente, servicio=servicio)
        setup.commit()
        solicitud_id = solicitud.id
        cliente_id = cliente.id
        cliente_email = cliente.email
        profesional_user_id = servicio.perfil.usuario_id
        setup.close()

        app.dependency_overrides[get_db] = lambda: session
        if rol == "profesional":
            p_user = session.get(Usuario, profesional_user_id)
            app.dependency_overrides[get_current_user] = lambda: SimulatedUser(id=p_user.id, email=p_user.email, rol="profesional")
        else:
            app.dependency_overrides[get_current_user] = lambda: SimulatedUser(id=cliente_id, email=cliente_email, rol="cliente")

        def boom():
            raise SQLAlchemyError("boom")

        monkeypatch.setattr(session, "commit", boom)
        with TestClient(app, raise_server_exceptions=True) as tc:
            with pytest.raises(SQLAlchemyError):
                tc.patch(f"/solicitudes/{solicitud_id}/{path}")

        # Verificacion con sesion independiente (misma tx externa) para leer estado persistido.
        session.close()
        verify = SASession(bind=connection, join_transaction_mode="create_savepoint", autoflush=False)
        try:
            persisted = verify.get(Solicitud, solicitud_id)
            assert persisted is not None
            assert persisted.estado == estado_esperado
        finally:
            verify.close()
    finally:
        if had_get_db:
            app.dependency_overrides[get_db] = prev_get_db
        else:
            app.dependency_overrides.pop(get_db, None)
        if had_user:
            app.dependency_overrides[get_current_user] = prev_user
        else:
            app.dependency_overrides.pop(get_current_user, None)
        session.close()
        setup.close()
        if outer_tx.is_active:
            outer_tx.rollback()
        connection.close()


def test_rf07_rollback_en_error_de_persistencia(
    test_engine,
    monkeypatch,
) -> None:
    """RF-07: si falla commit, no debe persistir presupuesto ni cambio de estado."""
    from sqlalchemy.exc import SQLAlchemyError
    from sqlalchemy.orm import Session as SASession
    from app.core.dependencies import get_current_user
    from app.db.session import get_db
    from app.main import app
    from tests.conftest import SimulatedUser

    # Aislamiento: una transaccion externa revertida al final. Las sesiones usan
    # join_transaction_mode="create_savepoint", por lo que sus commit() solo
    # confirman savepoints y NUNCA la transaccion externa.
    connection = test_engine.connect()
    outer_tx = connection.begin()
    setup = SASession(bind=connection, join_transaction_mode="create_savepoint", autoflush=False)
    session = SASession(bind=connection, join_transaction_mode="create_savepoint", autoflush=False)
    had_get_db = get_db in app.dependency_overrides
    prev_get_db = app.dependency_overrides.get(get_db)
    had_user = get_current_user in app.dependency_overrides
    prev_user = app.dependency_overrides.get(get_current_user)
    try:
        servicio = crear_servicio(setup)
        cliente = crear_usuario(setup, "cliente")
        solicitud = crear_solicitud(setup, cliente=cliente, servicio=servicio)
        setup.commit()
        solicitud_id = solicitud.id
        profesional_user_id = servicio.perfil.usuario_id
        prof_email = servicio.perfil.usuario.email
        setup.close()

        app.dependency_overrides[get_db] = lambda: session
        app.dependency_overrides[get_current_user] = lambda: SimulatedUser(id=profesional_user_id, email=prof_email, rol="profesional")

        def boom():
            raise SQLAlchemyError("boom")

        monkeypatch.setattr(session, "commit", boom)
        with TestClient(app, raise_server_exceptions=True) as tc:
            with pytest.raises(SQLAlchemyError):
                tc.patch(
                    f"/solicitudes/{solicitud_id}/presupuesto",
                    json={"monto_presupuesto": "999.99", "fecha_reunion": "2026-12-20T15:00:00-03:00"},
                )

        # Verificacion con sesion independiente (misma tx externa) para leer estado persistido.
        session.close()
        verify = SASession(bind=connection, join_transaction_mode="create_savepoint", autoflush=False)
        try:
            persisted = verify.get(Solicitud, solicitud_id)
            assert persisted is not None
            assert persisted.estado == "pendiente"
            assert persisted.monto_presupuesto is None
            assert persisted.fecha_reunion is None
        finally:
            verify.close()
    finally:
        if had_get_db:
            app.dependency_overrides[get_db] = prev_get_db
        else:
            app.dependency_overrides.pop(get_db, None)
        if had_user:
            app.dependency_overrides[get_current_user] = prev_user
        else:
            app.dependency_overrides.pop(get_current_user, None)
        session.close()
        setup.close()
        if outer_tx.is_active:
            outer_tx.rollback()
        connection.close()


def test_rf07_sigue_funcionando_despues_de_rf08(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Regresion: RF-07 responde presupuesto luego de integrar RF-08."""
    servicio = crear_servicio(db_session)
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente=cliente, servicio=servicio)
    como_profesional_dueno(servicio, client_as)

    response = client_with_db.patch(
        f"/solicitudes/{solicitud.id}/presupuesto",
        json={"monto_presupuesto": "123.45"},
    )

    assert response.status_code == 200
    assert response.json()["estado"] == "presupuestada"
