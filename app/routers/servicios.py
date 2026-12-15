"""Service endpoints for RF-04 (publish and edit own services, task 3.10).

Route paths, status codes and error messages follow the module contract
approved for this task and the security/authorization rules in
``docs/contratos-seguridad.md`` (role: ``profesional``; ownership: only the
caller's own profile; foreign or missing resources answer 404).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedUser, require_role
from app.db.session import get_db
from app.models import Servicio
from app.schemas.servicios import ServicioCreate, ServicioResponse, ServicioUpdate
from app.services.servicios import (
    CategoriaInactivaError,
    CategoriaNoEncontradaError,
    PerfilNoEncontradoError,
    ServicioNoEncontradoError,
    create_servicio as create_servicio_service,
    update_servicio as update_servicio_service,
)

router = APIRouter(prefix="/servicios", tags=["servicios"])

DbSession = Annotated[Session, Depends(get_db)]
ProfessionalUser = Annotated[AuthenticatedUser, Depends(require_role("profesional"))]


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ServicioResponse)
def crear_servicio(
    body: ServicioCreate,
    db: DbSession,
    user: ProfessionalUser,
) -> Servicio:
    """Publish an active service on the caller's own professional profile."""
    try:
        return create_servicio_service(
            db,
            usuario_id=user.id,
            titulo=body.titulo,
            descripcion=body.descripcion,
            condiciones=body.condiciones,
            categoria_id=body.categoria_id,
        )
    except PerfilNoEncontradoError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Perfil profesional no encontrado",
        ) from None
    except CategoriaNoEncontradaError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoría no encontrada",
        ) from None
    except CategoriaInactivaError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La categoría no está activa",
        ) from None


@router.patch("/{servicio_id}", response_model=ServicioResponse)
def editar_servicio(
    servicio_id: int,
    body: ServicioUpdate,
    db: DbSession,
    user: ProfessionalUser,
) -> Servicio:
    """Edit fields of a service owned by the caller.

    Missing and foreign services both answer 404 with the same body so the
    existence of other professionals' services is not revealed.
    """
    update_kwargs = {
        "titulo": body.titulo,
        "descripcion": body.descripcion,
        "categoria_id": body.categoria_id,
    }
    if "condiciones" in body.model_fields_set:
        update_kwargs["condiciones"] = body.condiciones

    try:
        return update_servicio_service(
            db,
            usuario_id=user.id,
            servicio_id=servicio_id,
            **update_kwargs,
        )
    except ServicioNoEncontradoError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Servicio no encontrado",
        ) from None
    except CategoriaNoEncontradaError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoría no encontrada",
        ) from None
    except CategoriaInactivaError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La categoría no está activa",
        ) from None
