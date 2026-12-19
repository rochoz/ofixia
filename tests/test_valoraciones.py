"""Pruebas de RF-09: valorar una solicitud finalizada (tarea 4.11).

Hay una prueba negativa por cada validación, en el orden del Roadmap:
solicitud inexistente o ajena (404), no finalizada (409) y ya valorada (409).
Las solicitudes se crean directamente en el estado necesario, así estas
pruebas no dependen de las rutas de RF-07 y RF-08.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    Categoria,
    PerfilProfesional,
    Servicio,
    Solicitud,
    Usuario,
    Valoracion,
)
from app.services.valoraciones import ValoracionDuplicadaError, valorar_solicitud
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


def crear_solicitud(
    db: Session, cliente: Usuario, estado: str = "finalizada"
) -> Solicitud:
    profesional = crear_usuario(db, "profesional")
    perfil = PerfilProfesional(usuario_id=profesional.id, nombre="Profesional")
    categoria = Categoria(nombre=f"Categoria {uuid4().hex[:8]}", activa=True)
    db.add_all([perfil, categoria])
    db.flush()
    servicio = Servicio(
        perfil_id=perfil.id,
        categoria_id=categoria.id,
        titulo="Instalación eléctrica",
        descripcion="Servicio de prueba",
        activo=True,
    )
    db.add(servicio)
    db.flush()
    solicitud = Solicitud(
        cliente_id=cliente.id,
        servicio_id=servicio.id,
        mensaje="Necesito un presupuesto",
        estado=estado,
    )
    db.add(solicitud)
    db.flush()
    return solicitud


def como_cliente(db: Session, client_as: Callable[..., TestClient]) -> Usuario:
    cliente = crear_usuario(db, "cliente")
    client_as(
        "cliente", SimulatedUser(id=cliente.id, email=cliente.email, rol="cliente")
    )
    return cliente


def url(solicitud_id: int) -> str:
    return f"/solicitudes/{solicitud_id}/valoracion"


def test_cliente_valora_su_solicitud_finalizada(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    cliente = como_cliente(db_session, client_as)
    solicitud = crear_solicitud(db_session, cliente)

    response = client_with_db.post(
        url(solicitud.id), json={"puntaje": 5, "comentario": "Excelente trabajo"}
    )

    assert response.status_code == 201
    body = response.json()
    assert body["solicitud_id"] == solicitud.id
    assert body["puntaje"] == 5
    assert body["comentario"] == "Excelente trabajo"
    assert body["fecha"] is not None


def test_comentario_ausente_devuelve_422(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    cliente = como_cliente(db_session, client_as)
    solicitud = crear_solicitud(db_session, cliente)

    response = client_with_db.post(url(solicitud.id), json={"puntaje": 3})

    assert response.status_code == 422
    assert db_session.get(Solicitud, solicitud.id).valoracion is None


def test_comentario_vacio_devuelve_422(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    cliente = como_cliente(db_session, client_as)
    solicitud = crear_solicitud(db_session, cliente)

    response = client_with_db.post(
        url(solicitud.id), json={"puntaje": 3, "comentario": ""}
    )

    assert response.status_code == 422
    assert db_session.get(Solicitud, solicitud.id).valoracion is None


def test_comentario_solo_espacios_devuelve_422(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    cliente = como_cliente(db_session, client_as)
    solicitud = crear_solicitud(db_session, cliente)

    response = client_with_db.post(
        url(solicitud.id), json={"puntaje": 3, "comentario": "   "}
    )

    assert response.status_code == 422
    assert db_session.get(Solicitud, solicitud.id).valoracion is None


# Validación 1: la solicitud existe y es propia.


def test_solicitud_inexistente_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    como_cliente(db_session, client_as)

    response = client_with_db.post(
        url(999999), json={"puntaje": 4, "comentario": "Buen trabajo"}
    )

    assert response.status_code == 404


def test_solicitud_ajena_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    otro_cliente = crear_usuario(db_session, "cliente")
    solicitud_ajena = crear_solicitud(db_session, otro_cliente)
    como_cliente(db_session, client_as)

    response = client_with_db.post(
        url(solicitud_ajena.id), json={"puntaje": 4, "comentario": "Buen trabajo"}
    )

    assert response.status_code == 404
    assert db_session.get(Solicitud, solicitud_ajena.id).valoracion is None


# Validación 2: la solicitud está finalizada.


@pytest.mark.parametrize(
    "estado", ["pendiente", "presupuestada", "aceptada", "rechazada"]
)
def test_solicitud_no_finalizada_devuelve_409(
    estado: str,
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    cliente = como_cliente(db_session, client_as)
    solicitud = crear_solicitud(db_session, cliente, estado=estado)

    response = client_with_db.post(
        url(solicitud.id), json={"puntaje": 4, "comentario": "Buen trabajo"}
    )

    assert response.status_code == 409


# Validación 3: la solicitud no fue valorada antes.


def test_segunda_valoracion_devuelve_409(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    cliente = como_cliente(db_session, client_as)
    solicitud = crear_solicitud(db_session, cliente)

    primera = client_with_db.post(
        url(solicitud.id), json={"puntaje": 5, "comentario": "Excelente"}
    )
    segunda = client_with_db.post(
        url(solicitud.id), json={"puntaje": 1, "comentario": "Malo"}
    )

    assert primera.status_code == 201
    assert segunda.status_code == 409
    valoraciones = db_session.query(Valoracion).filter_by(solicitud_id=solicitud.id)
    assert valoraciones.count() == 1


# Validaciones del cuerpo y de acceso.


@pytest.mark.parametrize("puntaje", [0, 6, -1])
def test_puntaje_fuera_de_rango_devuelve_422(
    puntaje: int,
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    cliente = como_cliente(db_session, client_as)
    solicitud = crear_solicitud(db_session, cliente)

    response = client_with_db.post(
        url(solicitud.id), json={"puntaje": puntaje, "comentario": "Comentario"}
    )

    assert response.status_code == 422


@pytest.mark.parametrize("puntaje", [True, False, "5", 4.5])
def test_puntaje_que_no_es_entero_devuelve_422(
    puntaje: object,
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    cliente = como_cliente(db_session, client_as)
    solicitud = crear_solicitud(db_session, cliente)

    response = client_with_db.post(
        url(solicitud.id), json={"puntaje": puntaje, "comentario": "Comentario"}
    )

    assert response.status_code == 422
    assert db_session.get(Solicitud, solicitud.id).valoracion is None


def test_campos_extra_devuelven_422(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    cliente = como_cliente(db_session, client_as)
    solicitud = crear_solicitud(db_session, cliente)

    response = client_with_db.post(
        url(solicitud.id), json={"puntaje": 5, "solicitud_id": 1}
    )

    assert response.status_code == 422


def test_profesional_no_puede_valorar_403(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente)
    client_as("profesional")

    response = client_with_db.post(
        url(solicitud.id), json={"puntaje": 5, "comentario": "Buen trabajo"}
    )

    assert response.status_code == 403


def test_sin_token_devuelve_401(client: TestClient) -> None:
    response = client.post(url(1), json={"puntaje": 5, "comentario": "Buen trabajo"})
    assert response.status_code == 401


# Errores de integridad en el servicio: solo la unicidad de solicitud_id
# significa "ya valorada"; cualquier otro error no se oculta.


def test_unicidad_de_solicitud_se_traduce_a_duplicada(db_session: Session) -> None:
    """Simula dos valoraciones simultáneas: la segunda choca con la unicidad."""
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente)
    assert solicitud.valoracion is None  # el servicio verá "sin valoración"
    db_session.execute(
        insert(Valoracion).values(
            solicitud_id=solicitud.id, puntaje=4, fecha=solicitud_fecha()
        )
    )

    with pytest.raises(ValoracionDuplicadaError):
        valorar_solicitud(
            db_session,
            cliente_id=cliente.id,
            solicitud_id=solicitud.id,
            puntaje=5,
            comentario=None,
        )


def test_otro_error_de_integridad_no_se_oculta(db_session: Session) -> None:
    """Un puntaje inválido que llega a la base viola el CHECK, no la unicidad."""
    cliente = crear_usuario(db_session, "cliente")
    solicitud = crear_solicitud(db_session, cliente)

    with pytest.raises(IntegrityError) as error:
        valorar_solicitud(
            db_session,
            cliente_id=cliente.id,
            solicitud_id=solicitud.id,
            puntaje=7,
            comentario=None,
        )

    assert not isinstance(error.value, ValoracionDuplicadaError)
    assert "ck_valoraciones_puntaje_rango" in str(error.value)


def solicitud_fecha() -> datetime:
    return datetime.now(UTC)
