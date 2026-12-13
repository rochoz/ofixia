"""Category endpoints for RF-02 (create, edit, deactivate as administrator).

Route paths, status codes and error messages follow the provisional contract
in ``docs/contrato-categoria.md`` (sections D and E); they still require
approval from Santiago (functional) and Michel (authorization).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedUser, get_current_user, require_role
from app.db.session import get_db
from app.models import Categoria
from app.schemas.categorias import CategoriaCreate, CategoriaResponse, CategoriaUpdate

router = APIRouter(prefix="/categorias", tags=["categorias"])

DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[AuthenticatedUser, Depends(get_current_user)]
AdminUser = Annotated[AuthenticatedUser, Depends(require_role("administrador"))]


@router.get("", response_model=list[CategoriaResponse])
def listar_categorias(
    db: DbSession,
    _user: CurrentUser,
) -> list[Categoria]:
    """List every category (active and inactive) for any authenticated user."""
    return list(db.scalars(select(Categoria).order_by(Categoria.id)).all())


@router.post("", status_code=status.HTTP_201_CREATED, response_model=CategoriaResponse)
def crear_categoria(
    body: CategoriaCreate,
    db: DbSession,
    _admin: AdminUser,
) -> Categoria:
    """Create a category enabled by default (decision A1, provisional)."""
    categoria = Categoria(nombre=body.nombre, activa=True)
    db.add(categoria)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una categoría con ese nombre",
        ) from None
    db.refresh(categoria)
    return categoria


@router.patch("/{categoria_id}", response_model=CategoriaResponse)
def editar_categoria(
    categoria_id: int,
    body: CategoriaUpdate,
    db: DbSession,
    _admin: AdminUser,
) -> Categoria:
    """Rename a category and/or set ``activa`` to false (never reactivate)."""
    categoria = db.get(Categoria, categoria_id)
    if categoria is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoría no encontrada",
        )
    if body.nombre is not None:
        categoria.nombre = body.nombre
    if body.activa is not None:
        categoria.activa = body.activa
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una categoría con ese nombre",
        ) from None
    db.refresh(categoria)
    return categoria
