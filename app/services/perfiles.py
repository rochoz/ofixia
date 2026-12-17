"""Domain operations for professional profiles (RF-03, task 3.12)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import PerfilProfesional

_USUARIO_ID_UNIQUE_CONSTRAINT = "perfiles_profesionales_usuario_id_key"


class PerfilProfesionalDuplicadoError(Exception):
    """Raised when the authenticated user already has a professional profile."""


def _es_unicidad_usuario(error: IntegrityError) -> bool:
    """Identify only the PostgreSQL unique constraint for profile ownership."""
    diagnostico = getattr(error.orig, "diag", None)
    return (
        getattr(diagnostico, "constraint_name", None)
        == _USUARIO_ID_UNIQUE_CONSTRAINT
    )


def crear_perfil_profesional(
    db: Session,
    *,
    usuario_id: int,
    nombre: str,
    presentacion: str | None,
    localidad: str | None,
    telefono: str | None,
) -> PerfilProfesional:
    """Create the caller's profile, protecting uniqueness against races."""
    try:
        existente = db.scalar(
            select(PerfilProfesional).where(
                PerfilProfesional.usuario_id == usuario_id
            )
        )
        if existente is not None:
            raise PerfilProfesionalDuplicadoError

        perfil = PerfilProfesional(
            usuario_id=usuario_id,
            nombre=nombre,
            presentacion=presentacion,
            localidad=localidad,
            telefono=telefono,
        )
        db.add(perfil)
        # Flush exposes uniqueness failures before the transaction is committed.
        db.flush()
        # Populate generated fields while rollback can still undo the transaction.
        db.refresh(perfil)
        db.commit()
    except PerfilProfesionalDuplicadoError:
        raise
    except IntegrityError as error:
        db.rollback()
        if _es_unicidad_usuario(error):
            raise PerfilProfesionalDuplicadoError from None
        raise
    except SQLAlchemyError:
        db.rollback()
        raise

    return perfil
