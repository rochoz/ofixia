"""Logica de negocio del registro y del login."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.usuario import Usuario


class EmailAlreadyRegisteredError(Exception):
    """El email ya pertenece a otra cuenta."""


class InvalidCredentialsError(Exception):
    """El email no existe o la contrasena no coincide."""


class InactiveUserError(Exception):
    """Las credenciales son validas pero la cuenta esta desactivada."""


def create_user(db: Session, email: str, password: str, rol: str) -> Usuario:
    """Crea un usuario activo con la contrasena hasheada.

    La restriccion unique del email evita duplicados: si ya existe,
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


def get_user_by_email(db: Session, email: str) -> Usuario | None:
    """Devuelve el usuario con ese email, o None si no existe."""
    return db.scalar(select(Usuario).where(Usuario.email == email))


def authenticate_user(db: Session, email: str, password: str) -> Usuario:
    """Verifica las credenciales y devuelve el usuario activo.

    Lanza InvalidCredentialsError si el email no existe o la contrasena
    no coincide, e InactiveUserError si la cuenta esta desactivada.
    """
    user = get_user_by_email(db, email)
    if user is None or not verify_password(password, user.password_hash):
        raise InvalidCredentialsError
    if not user.activo:
        raise InactiveUserError
    return user
