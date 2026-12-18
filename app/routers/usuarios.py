"""Endpoints de usuarios: desactivacion administrativa (tarea 4.13)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedUser, require_role
from app.db.session import get_db
from app.models import Usuario
from app.schemas.auth import UsuarioResponse
from app.services.usuarios import UserNotFoundError, deactivate_user

router = APIRouter(prefix="/usuarios", tags=["usuarios"])

DbSession = Annotated[Session, Depends(get_db)]
AdminUser = Annotated[AuthenticatedUser, Depends(require_role("administrador"))]


@router.patch("/{usuario_id}/desactivar", response_model=UsuarioResponse)
def desactivar_usuario(
    usuario_id: int,
    db: DbSession,
    _admin: AdminUser,
) -> Usuario:
    """Desactiva un usuario; solo el administrador puede hacerlo.

    Marca activo = False sin eliminar la fila. Si el usuario ya estaba
    inactivo responde 200 igual (idempotente). Un usuario inexistente
    responde 404.
    """
    try:
        return deactivate_user(db, usuario_id=usuario_id)
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado",
        ) from None
