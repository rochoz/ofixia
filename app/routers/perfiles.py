"""HTTP endpoints for professional profiles (RF-03, task 3.12, and RF-05
rating lookup, task 4.6)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedUser, get_current_user, require_role
from app.db.session import get_db
from app.models import PerfilProfesional, Valoracion
from app.schemas.perfiles import (
    PerfilProfesionalCreate,
    PerfilProfesionalResponse,
)
from app.schemas.valoraciones import ValoracionConsultaResponse
from app.services.perfiles import (
    PerfilProfesionalDuplicadoError,
    crear_perfil_profesional,
)
from app.services.valoraciones import (
    PerfilNoEncontradoError,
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
    except PerfilNoEncontradoError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Perfil no encontrado",
        ) from None
