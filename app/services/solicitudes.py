"""Operaciones de dominio para Solicitudes (RF-06, RF-07)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import PerfilProfesional, Servicio, Solicitud
from app.services.transiciones import validar_transicion

ESTADO_INICIAL = "pendiente"
ESTADO_PRESUPUESTADA = "presupuestada"


class ServicioNoDisponibleError(Exception):
    """Raised when the requested service does not exist or is inactive."""


class SolicitudNoEncontradaError(Exception):
    """La solicitud no existe o no pertenece al usuario."""


def crear_solicitud(
    db: Session,
    *,
    cliente_id: int,
    servicio_id: int,
    mensaje: str,
) -> Solicitud:
    """Create a pending request for an active service.

    The caller supplies the authenticated user's id, not a value from the
    request body. This service owns the service lookup and transaction.
    """
    servicio = db.get(Servicio, servicio_id)
    if servicio is None or not servicio.activo:
        raise ServicioNoDisponibleError

    solicitud = Solicitud(
        cliente_id=cliente_id,
        servicio_id=servicio.id,
        mensaje=mensaje,
        estado=ESTADO_INICIAL,
    )
    db.add(solicitud)
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    db.refresh(solicitud)
    return solicitud


def listar_solicitudes_propias(
    db: Session,
    *,
    usuario_id: int,
    rol: str,
) -> list[Solicitud]:
    """Devuelve las solicitudes del usuario segun su rol.

    El cliente ve las que creo; el profesional, las recibidas en sus servicios.
    """
    query = select(Solicitud).order_by(Solicitud.id.desc())
    if rol == "cliente":
        query = query.where(Solicitud.cliente_id == usuario_id)
    elif rol == "profesional":
        query = (
            query.join(Solicitud.servicio)
            .join(Servicio.perfil)
            .where(PerfilProfesional.usuario_id == usuario_id)
        )
    else:
        raise ValueError(f"Rol no soportado para consultar solicitudes: {rol}")
    return list(db.scalars(query).all())


def obtener_solicitud_propia(
    db: Session,
    *,
    solicitud_id: int,
    usuario_id: int,
    rol: str,
) -> Solicitud:
    """Devuelve una solicitud del usuario o lanza SolicitudNoEncontradaError."""
    if rol not in ("cliente", "profesional"):
        raise ValueError(f"Rol no soportado para consultar solicitudes: {rol}")

    solicitud = db.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise SolicitudNoEncontradaError

    if rol == "cliente":
        es_propia = solicitud.cliente_id == usuario_id
    elif rol == "profesional":
        es_propia = solicitud.servicio.perfil.usuario_id == usuario_id
    else:
        raise ValueError(f"Rol no soportado para consultar solicitudes: {rol}")

    if not es_propia:
        raise SolicitudNoEncontradaError
    return solicitud


def responder_presupuesto(
    db: Session,
    *,
    usuario_id: int,
    solicitud_id: int,
    monto_presupuesto: Decimal,
    fecha_reunion: datetime | None,
) -> Solicitud:
    """Respond to a pending request with a budget (RF-07).

    Ownership is resolved from the authenticated professional: the request must
    belong to a service whose profile owner is ``usuario_id``. A missing request
    and a request belonging to another professional both raise
    ``SolicitudNoEncontradaError`` so the API can answer 404 without revealing
    the resource exists. The state transition is validated before mutating.
    """
    solicitud = db.get(Solicitud, solicitud_id)
    if solicitud is None or solicitud.servicio.perfil.usuario_id != usuario_id:
        raise SolicitudNoEncontradaError

    # Validate transition before mutating so invalid states leave no dirty changes.
    validar_transicion(solicitud.estado, ESTADO_PRESUPUESTADA)

    solicitud.monto_presupuesto = monto_presupuesto
    solicitud.fecha_reunion = fecha_reunion
    solicitud.estado = ESTADO_PRESUPUESTADA
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    db.refresh(solicitud)
    return solicitud
