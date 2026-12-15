"""Dependencias de FastAPI para autenticacion y autorizacion por rol."""

from collections.abc import Callable
from typing import Annotated, Protocol

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.usuario import Usuario


class AuthenticatedUser(Protocol):
    """Forma que devuelve get_current_user.

    El modelo Usuario la cumple. Se mantiene para tipar los fixtures y las
    funciones que no necesitan la clase concreta.
    """

    id: int
    email: str
    rol: str
    activo: bool


# auto_error=False permite responder 401: FastAPI 0.115 devuelve 403 cuando
# falta el header Authorization.
bearer_scheme = HTTPBearer(auto_error=False)


def invalid_token_error() -> HTTPException:
    """Arma el 401 que se usa ante cualquier token ausente o invalido."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido o vencido",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> Usuario:
    """Devuelve el usuario activo identificado por el token Bearer.

    Responde 401 si falta el token, si es invalido o vencio, o si el
    usuario ya no existe o esta desactivado.
    """
    if credentials is None:
        raise invalid_token_error()

    try:
        claims = decode_access_token(credentials.credentials)
        user_id = int(claims["sub"])
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise invalid_token_error() from None

    user = db.get(Usuario, user_id)
    if user is None or not user.activo:
        raise invalid_token_error()
    return user


def require_role(*allowed_roles: str) -> Callable[..., AuthenticatedUser]:
    """Construye una dependencia que solo permite los roles indicados."""
    if not allowed_roles:
        raise ValueError("require_role requiere al menos un rol permitido")

    def check_role(
        current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    ) -> AuthenticatedUser:
        """Rechaza usuarios inactivos con 401 y roles no permitidos con 403."""
        if not current_user.activo:
            raise invalid_token_error()
        if current_user.rol not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tenés permisos para esta acción",
            )
        return current_user

    return check_role


def ensure_owner(
    current_user: AuthenticatedUser,
    owner_id: int,
) -> None:
    """Verifica que el usuario autenticado sea dueno del recurso.

    STUB: la propiedad se valida en cada endpoint. No consulta la base ni
    autoriza todavia, asi que no es un control de seguridad activo.
    """
    raise NotImplementedError(
        "ensure_owner es un stub de contrato pendiente de implementacion."
    )
