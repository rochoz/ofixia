"""Pydantic schemas for registration and login."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

# Public roles accepted by POST /registro. "administrador" is never allowed here.
UserRole = Literal["cliente", "profesional"]

# bcrypt rejects passwords longer than 72 bytes.
BCRYPT_MAX_BYTES = 72


def normalize_email(value: str) -> str:
    """Trim and lowercase an email so uniqueness does not depend on case."""
    return value.strip().lower()


class RegistroRequest(BaseModel):
    """Body of POST /registro: public sign-up as client or professional."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=BCRYPT_MAX_BYTES)
    rol: UserRole

    @field_validator("email")
    @classmethod
    def email_normalized(cls, value: str) -> str:
        """Store and compare emails in lowercase."""
        return normalize_email(value)

    @field_validator("password")
    @classmethod
    def password_within_bcrypt_limit(cls, value: str) -> str:
        """Check bytes, not characters, because accents use more than one byte."""
        if len(value.encode("utf-8")) > BCRYPT_MAX_BYTES:
            raise ValueError(f"La contraseña no puede superar los {BCRYPT_MAX_BYTES} bytes")
        return value


class LoginRequest(BaseModel):
    """Body of POST /login."""

    email: EmailStr
    password: str

    @field_validator("email")
    @classmethod
    def email_normalized(cls, value: str) -> str:
        """Look up the email exactly like registration stores it."""
        return normalize_email(value)


class UsuarioResponse(BaseModel):
    """Public user data. It has no field for password_hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    rol: str
    activo: bool


class TokenResponse(BaseModel):
    """Body returned by POST /login."""

    access_token: str
    token_type: str = "bearer"
