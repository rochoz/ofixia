"""Operaciones de dominio para Solicitudes (RF-06, RF-07)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import Servicio, Solicitud
from app.services.transiciones import validar_transicion

ESTADO_INICIAL = "pendiente"
ESTADO_PRESUPUESTADA = "presupuestada"


class ServicioNoDisponibleError(Exception):
    """Raised when the requested service does not exist or is inactive."""


class SolicitudNoEncontradaError(Exception):
    """Raised when a request does not exist or is not owned by the caller."""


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
