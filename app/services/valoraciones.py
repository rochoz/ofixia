"""Operaciones de dominio para Valoraciones (RF-09)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import Solicitud, Valoracion
from app.services.solicitudes import SolicitudNoEncontradaError

ESTADO_VALORABLE = "finalizada"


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
    except IntegrityError:
        # Two simultaneous ratings: the unique constraint rejects the second.
        db.rollback()
        raise ValoracionDuplicadaError from None
    except SQLAlchemyError:
        db.rollback()
        raise
    db.refresh(valoracion)
    return valoracion
