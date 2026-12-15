"""Pruebas del hash de contrasenas y de los tokens JWT."""

import jwt
import pytest

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_no_devuelve_la_contrasena() -> None:
    """El valor guardado es un hash bcrypt, no el texto plano."""
    password_hash = hash_password("secreto123")

    assert password_hash != "secreto123"
    assert password_hash.startswith(("$2a$", "$2b$", "$2y$"))
    assert len(password_hash) == 60


def test_dos_hashes_de_la_misma_clave_son_distintos() -> None:
    """Cada hash usa una sal aleatoria."""
    assert hash_password("secreto123") != hash_password("secreto123")


def test_verifica_la_contrasena_correcta() -> None:
    """La contrasena original coincide con su propio hash."""
    password_hash = hash_password("secreto123")

    assert verify_password("secreto123", password_hash) is True


def test_rechaza_la_contrasena_incorrecta() -> None:
    """Otra contrasena no coincide con el hash."""
    password_hash = hash_password("secreto123")

    assert verify_password("otra-clave", password_hash) is False


def test_un_hash_malformado_no_rompe_la_verificacion() -> None:
    """Un hash corrupto se trata como login fallido."""
    assert verify_password("secreto123", "no-es-un-hash") is False


def test_token_valido_conserva_id_y_rol() -> None:
    """El token nuevo lleva el id como string y el rol."""
    token = create_access_token(user_id=7, role="cliente")
    claims = decode_access_token(token)

    assert claims["sub"] == "7"
    assert claims["rol"] == "cliente"


def test_token_vencido_es_rechazado(monkeypatch: pytest.MonkeyPatch) -> None:
    """Un token vencido es rechazado."""
    monkeypatch.setattr(settings, "access_token_expire_minutes", -1)
    token = create_access_token(user_id=7, role="cliente")

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_token_manipulado_es_rechazado() -> None:
    """Cambiar la firma invalida el token."""
    header, payload, signature = create_access_token(7, "cliente").split(".")
    token_roto = f"{header}.{payload}.{signature[:-2]}xx"

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token_roto)


def test_token_firmado_con_otra_clave_es_rechazado(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Un token firmado con otro secreto es rechazado."""
    token = create_access_token(user_id=7, role="cliente")
    monkeypatch.setattr(settings, "secret_key", "otra-clave-de-prueba-con-mas-de-32-bytes")

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)
