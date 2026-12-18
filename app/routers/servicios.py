"""Service endpoints for publishing, editing, deactivation and search.

Tasks 3.10, 4.4 and 4.9. Route paths, status codes and error messages follow
module contracts and security/authorization rules in ``docs/contratos-seguridad.md``.
Search is available to any authenticated role; professionals own their services,
and administrators may deactivate any service. Foreign or missing resources
answer 404.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import StringConstraints
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedUser, get_current_user, require_role
from app.db.session import get_db
from app.models import Servicio
from app.schemas.servicios import ServicioCreate, ServicioResponse, ServicioUpdate
from app.services.servicios import (
    CategoriaInactivaError,
    CategoriaNoEncontradaError,
    PerfilNoEncontradoError,
    ServicioNoEncontradoError,
    create_servicio as create_servicio_service,
    deactivate_servicio as deactivate_servicio_service,
    search_servicios as search_servicios_service,
    update_servicio as update_servicio_service,
)

router = APIRouter(prefix="/servicios", tags=["servicios"])

DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[AuthenticatedUser, Depends(get_current_user)]
ProfessionalUser = Annotated[AuthenticatedUser, Depends(require_role("profesional"))]
DeactivatingUser = Annotated[
    AuthenticatedUser,
    Depends(require_role("profesional", "administrador")),
]

# Both filters are optional; a blank localidad is rejected with the standard
# FastAPI 422 instead of being silently treated as "not provided".
CategoriaIdQuery = Annotated[
    int | None,
    Query(gt=0, description="Identificador de categoría a filtrar"),
]
LocalidadQuery = Annotated[
    str | None,
    StringConstraints(strip_whitespace=True, min_length=1),
    Query(description="Localidad exacta del perfil profesional"),
]


@router.get("", response_model=list[ServicioResponse])
def buscar_servicios(
    db: DbSession,
    _user: CurrentUser,
    categoria_id: CategoriaIdQuery = None,
    localidad: LocalidadQuery = None,
) -> list[Servicio]:
    """Search services for any authenticated user (RF-05, task 4.9).

    Combines both optional filters and only returns active services. A
    non-existent category simply yields an empty list because the parameters
    are filters, not resources to look up.
    """
    return search_servicios_service(
        db,
        categoria_id=categoria_id,
        localidad=localidad,
    )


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


@router.patch("/{servicio_id}/desactivar", response_model=ServicioResponse)
def desactivar_servicio(
    servicio_id: int,
    db: DbSession,
    user: DeactivatingUser,
) -> Servicio:
    """Deactivate a service (task 4.4).

    The owning professional deactivates its own services; the administrator
    deactivates any service. Missing services and services owned by another
    professional both answer 404 with the same body so the existence of
    foreign resources is not revealed. Deactivating an already inactive
    service succeeds again (idempotent, 200).
    """
    try:
        return deactivate_servicio_service(
            db,
            usuario_id=user.id,
            rol=user.rol,
            servicio_id=servicio_id,
        )
    except ServicioNoEncontradoError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Servicio no encontrado",
        ) from None
