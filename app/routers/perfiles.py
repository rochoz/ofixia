"""HTTP endpoints for professional profiles (RF-03, tasks 3.12 and 4.5, and
RF-05 rating lookup, task 4.6)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedUser, get_current_user, require_role
from app.db.session import get_db
from app.models import PerfilProfesional, Valoracion
from app.schemas.perfiles import (
    PerfilProfesionalCreate,
    PerfilProfesionalResponse,
    PerfilProfesionalUpdate,
)
from app.schemas.valoraciones import ValoracionConsultaResponse
from app.services.perfiles import (
    PerfilNoEncontradoError,
    PerfilProfesionalDuplicadoError,
    crear_perfil_profesional,
    editar_perfil_profesional,
)
from app.services.valoraciones import (
    PerfilNoEncontradoError as PerfilValoracionNoEncontradoError,
    listar_valoraciones_de_perfil as listar_valoraciones_service,
)

router = APIRouter(prefix="/perfiles", tags=["perfiles"])

DbSession = Annotated[Session, Depends(get_db)]
ProfessionalUser = Annotated[
    AuthenticatedUser, Depends(require_role("profesional"))
]
# RF-05: cualquier rol autenticado consulta las valoraciones de un profesional.
CurrentUser = Annotated[AuthenticatedUser, Depends(get_current_user)]


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=PerfilProfesionalResponse,
)
def crear_perfil(
    body: PerfilProfesionalCreate,
    db: DbSession,
    user: ProfessionalUser,
) -> PerfilProfesional:
    """Create one professional profile linked to the authenticated user."""
    try:
        return crear_perfil_profesional(
            db,
            usuario_id=user.id,
            nombre=body.nombre,
            presentacion=body.presentacion,
            localidad=body.localidad,
            telefono=body.telefono,
        )
    except PerfilProfesionalDuplicadoError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe un perfil profesional para este usuario",
        ) from None


@router.get(
    "/{perfil_id}/valoraciones",
    response_model=list[ValoracionConsultaResponse],
)
def listar_valoraciones_de_perfil(
    perfil_id: int,
    db: DbSession,
    _user: CurrentUser,
) -> list[Valoracion]:
    """Devuelve las valoraciones de un profesional para cualquier rol
    autenticado (RF-05, tarea 4.6).

    Solo entran las valoraciones de las solicitudes de los servicios del perfil
    pedido. Un perfil inexistente responde 404 con el mismo detalle
    (`Perfil no encontrado`); un perfil sin valoraciones responde 200 con una
    lista vacía.
    """
    try:
        return listar_valoraciones_service(db, perfil_id=perfil_id)
    except PerfilValoracionNoEncontradoError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Perfil no encontrado",
        ) from None


@router.patch("/{perfil_id}", response_model=PerfilProfesionalResponse)
def editar_perfil(
    perfil_id: int,
    body: PerfilProfesionalUpdate,
    db: DbSession,
    user: ProfessionalUser,
) -> PerfilProfesional:
    """Edit fields of the caller's own professional profile (task 4.5).

    Missing profiles and profiles owned by another professional both answer
    404 with the same body so the existence of foreign resources is not
    revealed. Omitted fields keep their value; an explicit null clears the
    nullable column.
    """
    update_kwargs: dict[str, object] = {}
    for campo in ("nombre", "presentacion", "localidad", "telefono"):
        if campo in body.model_fields_set:
            update_kwargs[campo] = getattr(body, campo)

    try:
        return editar_perfil_profesional(
            db,
            usuario_id=user.id,
            perfil_id=perfil_id,
            **update_kwargs,
        )
    except PerfilNoEncontradoError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Perfil no encontrado",
        ) from None
