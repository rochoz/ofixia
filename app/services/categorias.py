"""Category domain operations for RF-02.

This module owns ORM access and transaction boundaries for categories.
Routers call these functions and translate domain errors to HTTP responses.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Categoria


class CategoriaNotFoundError(Exception):
    """Raised when a category cannot be found by id."""


class CategoriaNombreDuplicadoError(Exception):
    """Raised when a category name violates the unique-name constraint."""


def _is_nombre_unique_violation(exc: IntegrityError) -> bool:
    """Return True only when the integrity error matches the category name uniqueness."""
    constraint = getattr(getattr(exc, "orig", None), "diag", None)
    constraint_name = getattr(constraint, "constraint_name", None)
    return constraint_name == "categorias_nombre_key"


def list_categorias(db: Session) -> list[Categoria]:
    """Return every category (active and inactive), ordered by id."""
    return list(db.scalars(select(Categoria).order_by(Categoria.id)).all())


def create_categoria(db: Session, *, nombre: str) -> Categoria:
    """Create an enabled category.

    Commits and refreshes on success. Rolls back and raises
    ``CategoriaNombreDuplicadoError`` only for the category-name unique
    constraint.
    """
    categoria = Categoria(nombre=nombre, activa=True)
    db.add(categoria)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if _is_nombre_unique_violation(exc):
            raise CategoriaNombreDuplicadoError from None
        raise
    db.refresh(categoria)
    return categoria


def update_categoria(
    db: Session,
    *,
    categoria_id: int,
    nombre: str | None,
    activa: bool | None,
) -> Categoria:
    """Rename and/or deactivate a category.

    The schema prevents reactivation; this service assumes already-validated
    input. Deactivating an already inactive category is idempotent (returns the
    category after a successful commit). Commits/refreshes on success and rolls
    back before raising domain errors for known cases.
    """
    categoria = db.get(Categoria, categoria_id)
    if categoria is None:
        raise CategoriaNotFoundError

    if nombre is not None:
        categoria.nombre = nombre
    if activa is not None:
        categoria.activa = activa

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if _is_nombre_unique_violation(exc):
            raise CategoriaNombreDuplicadoError from None
        raise
    db.refresh(categoria)
    return categoria
