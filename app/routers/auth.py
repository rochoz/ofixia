"""Endpoints de autenticacion: registro."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.auth import RegistroRequest, UsuarioResponse
from app.services.auth_service import EmailAlreadyRegisteredError, create_user

router = APIRouter(tags=["auth"])


@router.post(
    "/registro",
    response_model=UsuarioResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    payload: RegistroRequest,
    db: Annotated[Session, Depends(get_db)],
) -> UsuarioResponse:
    """Registra un cliente o profesional y devuelve sus datos publicos."""
    try:
        user = create_user(db, payload.email, payload.password, payload.rol)
    except EmailAlreadyRegisteredError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El email ya está registrado",
        ) from None

    return UsuarioResponse.model_validate(user)
