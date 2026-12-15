"""Integrity tests for the Solicitud model (task 3.3).

Run against the isolated PostgreSQL database configured through
``TEST_DATABASE_URL``; each test skips when that variable is unset.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Solicitud
from tests.models.conftest import (
    crear_categoria,
    crear_perfil,
    crear_servicio,
    crear_solicitud,
    crear_usuario,
    uniq,
)


def test_solicitud_pendiente_valida_se_inserta(db_session: Session) -> None:
    """A pending request without budget or meeting date is persisted (RF-06)."""
    solicitud = crear_solicitud(db_session, estado="pendiente")
    assert solicitud.id is not None
    assert solicitud.estado == "pendiente"
    assert solicitud.monto_presupuesto is None
    assert solicitud.fecha_reunion is None


def test_monto_y_fecha_admiten_nulo(db_session: Session) -> None:
    """monto_presupuesto and fecha_reunion are NULL until quoted (RF-06/RF-07)."""
    solicitud = crear_solicitud(
        db_session,
        monto_presupuesto=None,
        fecha_reunion=None,
        estado="pendiente",
    )
    assert solicitud.monto_presupuesto is None
    assert solicitud.fecha_reunion is None


def test_monto_con_valor_y_fecha_reunion_se_guardan(db_session: Session) -> None:
    """A quoted request stores the amount and optional meeting date (RF-07)."""
    fecha = datetime.now(timezone.utc) + timedelta(days=3)
    solicitud = crear_solicitud(
        db_session,
        monto_presupuesto=Decimal("1500.50"),
        fecha_reunion=fecha,
        estado="presupuestada",
    )
    assert solicitud.monto_presupuesto == Decimal("1500.50")
    assert solicitud.fecha_reunion is not None


def test_cliente_id_invalido_viola_fk(db_session: Session) -> None:
    """cliente_id must reference an existing usuarios row."""
    datos: dict[str, object] = {
        "cliente_id": crear_usuario(db_session).id,
        "servicio_id": crear_servicio(db_session).id,
        "mensaje": uniq("mensaje"),
        "monto_presupuesto": None,
        "fecha_reunion": None,
        "estado": "pendiente",
    }
    datos["cliente_id"] = 999_999
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(Solicitud(**datos))
            db_session.flush()


def test_servicio_id_invalido_viola_fk(db_session: Session) -> None:
    """servicio_id must reference an existing servicios row."""
    datos: dict[str, object] = {
        "cliente_id": crear_usuario(db_session).id,
        "servicio_id": crear_servicio(db_session).id,
        "mensaje": uniq("mensaje"),
        "monto_presupuesto": None,
        "fecha_reunion": None,
        "estado": "pendiente",
    }
    datos["servicio_id"] = 999_999
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(Solicitud(**datos))
            db_session.flush()


@pytest.mark.parametrize("campo", ["cliente_id", "servicio_id", "mensaje", "estado"])
def test_columnas_obligatorias_no_admiten_nulo(db_session: Session, campo: str) -> None:
    """cliente_id, servicio_id, mensaje and estado are NOT NULL (guia 2.6)."""
    datos: dict[str, object] = {
        "cliente_id": crear_usuario(db_session).id,
        "servicio_id": crear_servicio(db_session).id,
        "mensaje": uniq("mensaje"),
        "monto_presupuesto": None,
        "fecha_reunion": None,
        "estado": "pendiente",
    }
    datos[campo] = None
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(Solicitud(**datos))
            db_session.flush()


def test_eliminar_servicio_referenciado_falla(db_session: Session) -> None:
    """A service referenced by a request cannot be deleted (FK without cascade)."""
    servicio = crear_servicio(db_session)
    crear_solicitud(db_session, servicio=servicio)
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(servicio)
            db_session.flush()


def test_eliminar_cliente_referenciado_falla(db_session: Session) -> None:
    """A client referenced by a request cannot be deleted (FK without cascade)."""
    cliente = crear_usuario(db_session)
    crear_solicitud(db_session, cliente=cliente)
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(cliente)
            db_session.flush()


def test_relaciones_cliente_servicio_y_valoracion(db_session: Session) -> None:
    """Solicitud links client, service and at most one rating (SRS 2.2)."""
    cliente = crear_usuario(db_session)
    perfil = crear_perfil(db_session)
    categoria = crear_categoria(db_session)
    servicio = crear_servicio(db_session, perfil=perfil, categoria=categoria)
    solicitud = crear_solicitud(db_session, cliente=cliente, servicio=servicio)
    db_session.flush()
    assert solicitud.cliente is cliente
    assert solicitud.servicio is servicio
    assert solicitud.valoracion is None
