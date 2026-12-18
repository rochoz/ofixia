"""Service domain operations for publishing, editing, deactivation and search.

This module owns ORM access and transaction boundaries for services.
Routers call these functions and translate domain errors to HTTP responses.

Ownership is always resolved from ``usuario_id`` (the authenticated user):
clients never send a profile id, so a foreign service cannot be reached by
forging identifiers in the body or the path.
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Categoria, PerfilProfesional, Servicio

_CONDICIONES_NO_ENVIADAS = object()


class ServicioNoEncontradoError(Exception):
    """Raised when a service does not exist or is not owned by the caller."""


class PerfilNoEncontradoError(Exception):
    """Raised when the authenticated professional has no profile yet."""


class CategoriaNoEncontradaError(Exception):
    """Raised when the target category does not exist."""


class CategoriaInactivaError(Exception):
    """Raised when the target category exists but is not active."""


def _get_perfil_propio(db: Session, usuario_id: int) -> PerfilProfesional:
    """Return the caller's professional profile or raise the domain error."""
    perfil = db.scalar(
        select(PerfilProfesional).where(PerfilProfesional.usuario_id == usuario_id)
    )
    if perfil is None:
        raise PerfilNoEncontradoError
    return perfil


def _validar_categoria(db: Session, categoria_id: int) -> Categoria:
    """Return an active category or raise the matching domain error."""
    categoria = db.get(Categoria, categoria_id)
    if categoria is None:
        raise CategoriaNoEncontradaError
    if not categoria.activa:
        raise CategoriaInactivaError
    return categoria


def create_servicio(
    db: Session,
    *,
    usuario_id: int,
    titulo: str,
    descripcion: str,
    categoria_id: int,
    condiciones: str | None = None,
) -> Servicio:
    """Publish a service on the caller's own profile (always active).

    Validates that the caller owns a professional profile and that the
    category exists and is active before adding any row, so domain errors
    never require a rollback. Commits and refreshes on success; rolls back
    and re-raises on commit failures.
    """
    perfil = _get_perfil_propio(db, usuario_id)
    _validar_categoria(db, categoria_id)

    servicio = Servicio(
        perfil_id=perfil.id,
        categoria_id=categoria_id,
        titulo=titulo,
        descripcion=descripcion,
        condiciones=condiciones,
        activo=True,
    )
    db.add(servicio)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(servicio)
    return servicio


def update_servicio(
    db: Session,
    *,
    usuario_id: int,
    servicio_id: int,
    titulo: str | None = None,
    descripcion: str | None = None,
    categoria_id: int | None = None,
    condiciones: str | None | object = _CONDICIONES_NO_ENVIADAS,
) -> Servicio:
    """Edit fields of a service owned by the caller.

    ``condiciones`` uses an internal sentinel to distinguish an omitted field
    from an explicit ``None``; the latter clears the nullable column. Other
    ``None`` values mean "field not provided" because their schema validation
    rejects explicit nulls. A missing service and a service owned by another
    professional both raise
    ``ServicioNoEncontradoError`` so the API answers 404 and the existence of
    foreign resources stays hidden. When ``categoria_id`` changes, the new
    category must exist and be active; validation happens before mutating, so
    domain errors leave no dirty state. Commits and refreshes on success;
    rolls back and re-raises on commit failures.
    """
    servicio = db.get(Servicio, servicio_id)
    if servicio is None or servicio.perfil.usuario_id != usuario_id:
        raise ServicioNoEncontradoError

    # Validate before mutating so a domain error never leaves dirty state.
    if categoria_id is not None:
        _validar_categoria(db, categoria_id)

    if titulo is not None:
        servicio.titulo = titulo
    if descripcion is not None:
        servicio.descripcion = descripcion
    if condiciones is not _CONDICIONES_NO_ENVIADAS:
        servicio.condiciones = condiciones
    if categoria_id is not None:
        servicio.categoria_id = categoria_id

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(servicio)
    return servicio


def search_servicios(
    db: Session,
    *,
    categoria_id: int | None = None,
    localidad: str | None = None,
) -> list[Servicio]:
    """Return active services matching the optional RF-05 filters.

    Only services with ``activo = true`` are considered (Roadmap 4.9). The
    filters combine: ``categoria_id`` compares against the service category and
    ``localidad`` compares case-insensitively against the owning professional
    profile's text. Profiles without ``localidad`` never match a localidad
    filter because ``NULL`` never compares equal.

    Services belonging to an inactive category are still listed: no source
    defines an automatic hiding rule for that case (see
    ``docs/contrato-categoria.md``, pending decision A2).

    Read-only operation: it never commits. A missing category simply yields an
    empty result because the parameters are filters, not resources to fetch.
    """
    stmt = select(Servicio).where(Servicio.activo.is_(True))

    if categoria_id is not None:
        stmt = stmt.where(Servicio.categoria_id == categoria_id)

    if localidad is not None:
        normalized = localidad.strip().lower()
        stmt = stmt.join(Servicio.perfil).where(
            func.lower(PerfilProfesional.localidad) == normalized
        )

    stmt = stmt.order_by(Servicio.id)
    return list(db.scalars(stmt).all())


def deactivate_servicio(
    db: Session,
    *,
    usuario_id: int,
    rol: str,
    servicio_id: int,
) -> Servicio:
    """Deactivate a service (never deletes the row).

    The administrator may deactivate any service; any other role only a
    service owned by its own professional profile. A missing service and a
    service owned by another professional both raise
    ``ServicioNoEncontradoError`` so the API answers 404 with the same body
    and the existence of foreign resources stays hidden. Deactivating an
    already inactive service is idempotent: the row is committed unchanged
    and returned. Commits and refreshes on success; rolls back and re-raises
    on commit failures.
    """
    servicio = db.get(Servicio, servicio_id)
    if servicio is None:
        raise ServicioNoEncontradoError
    if rol != "administrador" and servicio.perfil.usuario_id != usuario_id:
        raise ServicioNoEncontradoError

    servicio.activo = False
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(servicio)
    return servicio
