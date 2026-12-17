"""Pruebas de RF-06: solicitar presupuesto (tareas 3.11 y 4.7).

Usan la base de pruebas aislada (TEST_DATABASE_URL) y se omiten si no está
configurada. La autenticación se simula con client_as (tarea 2.8).
"""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal
from uuid import uuid4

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
