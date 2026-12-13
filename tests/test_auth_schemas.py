"""Unit tests for the auth schemas. They do not need a database."""

import pytest
from pydantic import ValidationError

from app.schemas.auth import LoginRequest, RegistroRequest, TokenResponse, UsuarioResponse


def test_registro_acepta_un_cliente_valido() -> None:
    """A valid client payload is accepted and the email is normalized."""
    data = RegistroRequest(email="Ana@Example.com", password="secreto123", rol="cliente")

    assert data.email == "ana@example.com"
    assert data.rol == "cliente"


def test_registro_rechaza_el_rol_administrador() -> None:
    """The public sign-up cannot request the admin role."""
    with pytest.raises(ValidationError):
        RegistroRequest(email="ana@example.com", password="secreto123", rol="administrador")


def test_registro_rechaza_password_corta() -> None:
    """Passwords shorter than 8 characters are rejected."""
    with pytest.raises(ValidationError):
        RegistroRequest(email="ana@example.com", password="corta", rol="cliente")


def test_registro_rechaza_password_de_mas_de_72_bytes() -> None:
    """40 accented characters are 80 bytes in UTF-8, over the bcrypt limit."""
    password_larga = "á" * 40

    with pytest.raises(ValidationError):
        RegistroRequest(email="ana@example.com", password=password_larga, rol="cliente")


def test_registro_rechaza_email_invalido() -> None:
    """A string without email format is rejected."""
    with pytest.raises(ValidationError):
        RegistroRequest(email="no-es-un-email", password="secreto123", rol="cliente")


def test_login_normaliza_el_email() -> None:
    """Login looks up the same normalized email that registration stores."""
    data = LoginRequest(email="ANA@EXAMPLE.COM", password="secreto123")

    assert data.email == "ana@example.com"


def test_usuario_response_no_expone_el_hash() -> None:
    """The public user schema only exposes the agreed fields."""
    assert set(UsuarioResponse.model_fields) == {"id", "email", "rol", "activo"}


def test_token_response_usa_bearer_por_defecto() -> None:
    """The token type defaults to the contract value."""
    assert TokenResponse(access_token="abc").token_type == "bearer"
