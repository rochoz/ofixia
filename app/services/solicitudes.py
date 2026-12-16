"""Operaciones de dominio para Solicitudes (RF-06)."""

from __future__ import annotations

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import Servicio, Solicitud

ESTADO_INICIAL = "pendiente"


class ServicioNoDisponibleError(Exception):
    """Raised when the requested service does not exist or is inactive."""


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
