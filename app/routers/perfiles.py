"""HTTP endpoints for professional profiles (RF-03, task 3.12)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedUser, require_role
from app.db.session import get_db
from app.models import PerfilProfesional
from app.schemas.perfiles import (
    PerfilProfesionalCreate,
    PerfilProfesionalResponse,
)
from app.services.perfiles import (
    PerfilProfesionalDuplicadoError,
    crear_perfil_profesional,
)

router = APIRouter(prefix="/perfiles", tags=["perfiles"])

DbSession = Annotated[Session, Depends(get_db)]
ProfessionalUser = Annotated[
    AuthenticatedUser, Depends(require_role("profesional"))
]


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
