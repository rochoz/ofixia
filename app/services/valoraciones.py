"""Operaciones de dominio para Valoraciones (RF-09 y consulta RF-05)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import PerfilProfesional, Servicio, Solicitud, Valoracion
from app.services.solicitudes import SolicitudNoEncontradaError

ESTADO_VALORABLE = "finalizada"
# Nombre que PostgreSQL asigna a UniqueConstraint("solicitud_id") en la migración inicial.
UNICIDAD_SOLICITUD = "valoraciones_solicitud_id_key"


class SolicitudNoFinalizadaError(Exception):
    """Raised when the request is not in the 'finalizada' state."""


class ValoracionDuplicadaError(Exception):
    """Raised when the request already has a rating."""


class PerfilNoEncontradoError(Exception):
    """Raised when the professional profile does not exist."""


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


def listar_valoraciones_de_perfil(db: Session, *, perfil_id: int) -> list[Valoracion]:
    """Return the ratings of one professional profile (RF-05, task 4.6).

    Read-only operation: it never commits. The rows travel from ``Valoracion``
    through ``Solicitud`` and ``Servicio`` up to the owning profile, so only
    the ratings of the requested professional are returned (Roadmap 6.3). A
    missing profile raises ``PerfilNoEncontradoError`` so the API answers 404;
    an existing profile without ratings yields an empty list. Results keep a
    deterministic order by rating id.
    """
    perfil_existe = db.scalar(
        select(PerfilProfesional.id).where(PerfilProfesional.id == perfil_id)
    )
    if perfil_existe is None:
        raise PerfilNoEncontradoError

    stmt = (
        select(Valoracion)
        .join(Valoracion.solicitud)
        .join(Solicitud.servicio)
        .join(Servicio.perfil)
        .where(PerfilProfesional.id == perfil_id)
        .order_by(Valoracion.id)
    )
    return list(db.scalars(stmt).all())


def _restriccion_violada(exc: IntegrityError) -> str | None:
    """Return the name of the constraint reported by PostgreSQL, if any."""
    diag = getattr(exc.orig, "diag", None)
    return getattr(diag, "constraint_name", None)
