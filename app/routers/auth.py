"""Endpoints de autenticacion: registro y login."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.rate_limit import limiter
from app.core.security import create_access_token
from app.db.session import get_db
from app.schemas.auth import LoginRequest, RegistroRequest, TokenResponse, UsuarioResponse
from app.services.auth_service import (
    EmailAlreadyRegisteredError,
    InactiveUserError,
    InvalidCredentialsError,
    authenticate_user,
    create_user,
)

router = APIRouter(tags=["auth"])


@router.post(
    "/registro",
    response_model=UsuarioResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit(settings.rate_limit_registro)
def register_user(
    request: Request,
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


@router.post("/login", response_model=TokenResponse)
@limiter.limit(settings.rate_limit_login)
def login(
    request: Request,
    payload: LoginRequest,
    db: Annotated[Session, Depends(get_db)],
) -> TokenResponse:
    """Devuelve un JWT cuando el email y la contrasena son validos."""
    try:
        user = authenticate_user(db, payload.email, payload.password)
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
        ) from None
    except InactiveUserError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario inactivo",
        ) from None

    token = create_access_token(user.id, user.rol)
    return TokenResponse(access_token=token)
