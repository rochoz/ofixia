"""Domain operations for professional profiles (RF-03, tasks 3.12 and 4.5)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import PerfilProfesional

_USUARIO_ID_UNIQUE_CONSTRAINT = "perfiles_profesionales_usuario_id_key"
_CAMPO_NO_ENVIADO = object()


class PerfilProfesionalDuplicadoError(Exception):
    """Raised when the authenticated user already has a professional profile."""


class PerfilNoEncontradoError(Exception):
    """Raised when a profile does not exist or is not owned by the caller."""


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


def editar_perfil_profesional(
    db: Session,
    *,
    usuario_id: int,
    perfil_id: int,
    nombre: str | None | object = _CAMPO_NO_ENVIADO,
    presentacion: str | None | object = _CAMPO_NO_ENVIADO,
    localidad: str | None | object = _CAMPO_NO_ENVIADO,
    telefono: str | None | object = _CAMPO_NO_ENVIADO,
) -> PerfilProfesional:
    """Edit fields of the caller's professional profile.

    Every argument uses an internal sentinel to distinguish an omitted field
    from an explicit ``None``, which clears the nullable column. A missing
    profile and a profile owned by another user both raise
    ``PerfilNoEncontradoError`` so the API answers 404 with the same body and
    the existence of foreign resources stays hidden. Commits and refreshes on
    success; rolls back and re-raises on commit failures.
    """
    perfil = db.get(PerfilProfesional, perfil_id)
    if perfil is None or perfil.usuario_id != usuario_id:
        raise PerfilNoEncontradoError

    if nombre is not _CAMPO_NO_ENVIADO:
        perfil.nombre = nombre
    if presentacion is not _CAMPO_NO_ENVIADO:
        perfil.presentacion = presentacion
    if localidad is not _CAMPO_NO_ENVIADO:
        perfil.localidad = localidad
    if telefono is not _CAMPO_NO_ENVIADO:
        perfil.telefono = telefono

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(perfil)
    return perfil
