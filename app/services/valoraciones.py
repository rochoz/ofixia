"""Operaciones de dominio para Valoraciones (RF-09)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import Solicitud, Valoracion
from app.services.solicitudes import SolicitudNoEncontradaError

ESTADO_VALORABLE = "finalizada"
# Nombre que PostgreSQL asigna a UniqueConstraint("solicitud_id") en la migración inicial.
UNICIDAD_SOLICITUD = "valoraciones_solicitud_id_key"


class SolicitudNoFinalizadaError(Exception):
    """Raised when the request is not in the 'finalizada' state."""


class ValoracionDuplicadaError(Exception):
    """Raised when the request already has a rating."""


def valorar_solicitud(
    db: Session,
    *,
    cliente_id: int,
    solicitud_id: int,
    puntaje: int,
    comentario: str | None,
) -> Valoracion:
    """Rate a finished request once (RF-09).

    Validations run in the order agreed in the Roadmap (4.11):
    1. the request exists and belongs to the authenticated client
       (otherwise ``SolicitudNoEncontradaError`` so the API answers 404
       without revealing that it exists);
    2. the request is 'finalizada' (``SolicitudNoFinalizadaError``);
    3. the request was not rated before (``ValoracionDuplicadaError``).
    """
    solicitud = db.get(Solicitud, solicitud_id)
    if solicitud is None or solicitud.cliente_id != cliente_id:
        raise SolicitudNoEncontradaError

    if solicitud.estado != ESTADO_VALORABLE:
        raise SolicitudNoFinalizadaError

    if solicitud.valoracion is not None:
        raise ValoracionDuplicadaError

    valoracion = Valoracion(
        solicitud_id=solicitud.id,
        puntaje=puntaje,
        comentario=comentario,
        fecha=datetime.now(UTC),
    )
    db.add(valoracion)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        # Only the unique constraint on solicitud_id means "already rated"
        # (two simultaneous ratings). Any other integrity error is re-raised.
        if _restriccion_violada(exc) == UNICIDAD_SOLICITUD:
            raise ValoracionDuplicadaError from None
        raise
    except SQLAlchemyError:
        db.rollback()
        raise
    db.refresh(valoracion)
    return valoracion


def _restriccion_violada(exc: IntegrityError) -> str | None:
    """Return the name of the constraint reported by PostgreSQL, if any."""
    diag = getattr(exc.orig, "diag", None)
    return getattr(diag, "constraint_name", None)
