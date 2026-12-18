"""Operaciones de dominio para usuarios (tarea 4.13)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Usuario


class UserNotFoundError(Exception):
    """El usuario solicitado no existe."""


def deactivate_user(db: Session, *, usuario_id: int) -> Usuario:
    """Desactiva un usuario sin eliminar la fila.

    Marca activo = False y confirma el cambio. Si el usuario ya estaba
    inactivo, la operacion es idempotente y devuelve la fila sin cambios.
    """
    usuario = db.get(Usuario, usuario_id)
    if usuario is None:
        raise UserNotFoundError

    usuario.activo = False
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(usuario)
    return usuario
