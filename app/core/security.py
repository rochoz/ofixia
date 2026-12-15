"""Hash de contrasenas y creacion de tokens JWT."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import settings


def hash_password(plain_password: str) -> str:
    """Devuelve el hash bcrypt de una contrasena en texto plano."""
    password_bytes = plain_password.encode("utf-8")
    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Devuelve True si la contrasena coincide con el hash bcrypt."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except ValueError:
        # Un hash malformado cuenta como credencial invalida, no como error 500.
        return False


def create_access_token(user_id: int, role: str) -> str:
    """Crea un JWT firmado con el id y el rol del usuario."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "rol": role,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> dict:
    """Valida el JWT y devuelve sus claims.

    Lanza jwt.InvalidTokenError si el token es invalido o vencio.
    """
    return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
