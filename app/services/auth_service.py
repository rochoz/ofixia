"""Logica de negocio del registro de usuarios."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.usuario import Usuario


class EmailAlreadyRegisteredError(Exception):
    """El email ya pertenece a otra cuenta."""


def create_user(db: Session, email: str, password: str, rol: str) -> Usuario:
    """Crea un usuario activo con la contrasena hasheada.

    La restriccion unique del email  para evitar duplicados: si ya existe,
    se lanza EmailAlreadyRegisteredError.
    """
    user = Usuario(
        email=email,
        password_hash=hash_password(password),
        rol=rol,
        activo=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise EmailAlreadyRegisteredError from None
    db.refresh(user)
    return user
