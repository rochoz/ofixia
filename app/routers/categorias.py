"""Category endpoints for RF-02 (create, edit, deactivate as administrator).

Route paths, status codes and error messages follow the module contract in
``docs/contratos-modulos.md`` and security/authorization rules in
``docs/contratos-seguridad.md``.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedUser, get_current_user, require_role
from app.db.session import get_db
from app.models import Categoria
from app.schemas.categorias import CategoriaCreate, CategoriaResponse, CategoriaUpdate
from app.services.categorias import (
    CategoriaNombreDuplicadoError,
    CategoriaNotFoundError,
    create_categoria as create_categoria_service,
    list_categorias as list_categorias_service,
    update_categoria as update_categoria_service,
)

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
    return list_categorias_service(db)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=CategoriaResponse)
def crear_categoria(
    body: CategoriaCreate,
    db: DbSession,
    _admin: AdminUser,
) -> Categoria:
    """Create a category enabled by default."""
    try:
        return create_categoria_service(db, nombre=body.nombre)
    except CategoriaNombreDuplicadoError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una categoría con ese nombre",
        ) from None


@router.patch("/{categoria_id}", response_model=CategoriaResponse)
def editar_categoria(
    categoria_id: int,
    body: CategoriaUpdate,
    db: DbSession,
    _admin: AdminUser,
) -> Categoria:
    """Rename a category and/or set ``activa`` to false (never reactivate)."""
    try:
        return update_categoria_service(
            db,
            categoria_id=categoria_id,
            nombre=body.nombre,
            activa=body.activa,
        )
    except CategoriaNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoría no encontrada",
        ) from None
    except CategoriaNombreDuplicadoError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una categoría con ese nombre",
        ) from None
