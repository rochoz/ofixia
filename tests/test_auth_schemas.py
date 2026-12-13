"""Unit tests for auth schemas, security settings, and dependencies."""

from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.core.config import Settings
from app.core.dependencies import ensure_owner, get_current_user, require_role
from app.schemas.auth import (
    BCRYPT_MAX_BYTES,
    LoginRequest,
    RegistroRequest,
    TokenResponse,
    UsuarioResponse,
)

VALID_DATABASE_URL = "postgresql+psycopg://app:example-password@localhost:5432/app"
VALID_SECRET_KEY = "a" * 32


def test_registro_acepta_un_cliente_valido() -> None:
    """A valid client payload is accepted and the email is normalized."""
    data = RegistroRequest(email="Ana@Example.com", password="secreto123", rol="cliente")

    assert data.email == "ana@example.com"
    assert data.rol == "cliente"


def test_registro_acepta_un_profesional_valido() -> None:
    """A valid professional payload is accepted."""
    data = RegistroRequest(email="pro@example.com", password="secreto123", rol="profesional")

    assert data.email == "pro@example.com"
    assert data.rol == "profesional"


@pytest.mark.parametrize("rol_invalido", ["administrador", "superadmin", ""])
def test_registro_rechaza_roles_no_permitidos(rol_invalido: str) -> None:
    """Public sign-up rejects admin and any role outside cliente/profesional."""
    with pytest.raises(ValidationError):
        RegistroRequest(email="ana@example.com", password="secreto123", rol=rol_invalido)


def test_registro_rechaza_password_corta() -> None:
    """Passwords shorter than 8 characters are rejected."""
    with pytest.raises(ValidationError):
        RegistroRequest(email="ana@example.com", password="corta", rol="cliente")


def test_registro_rechaza_password_solo_espacios() -> None:
    """Whitespace-only passwords are rejected even when length >= 8."""
    with pytest.raises(ValidationError):
        RegistroRequest(email="ana@example.com", password=" " * 8, rol="cliente")


def test_registro_rechaza_password_de_mas_de_72_bytes() -> None:
    """40 accented characters are 80 bytes in UTF-8, over the bcrypt limit."""
    password_larga = "á" * 40

    with pytest.raises(ValidationError):
        RegistroRequest(email="ana@example.com", password=password_larga, rol="cliente")


def test_registro_rechaza_campos_adicionales() -> None:
    """Unexpected fields like activo or is_admin are rejected."""
    with pytest.raises(ValidationError):
        RegistroRequest(
            email="ana@example.com",
            password="secreto123",
            rol="cliente",
            activo=False,
            is_admin=True,
        )


def test_registro_rechaza_email_invalido() -> None:
    """A string without email format is rejected."""
    with pytest.raises(ValidationError):
        RegistroRequest(email="no-es-un-email", password="secreto123", rol="cliente")


def test_login_normaliza_el_email() -> None:
    """Login looks up the same normalized email that registration stores."""
    data = LoginRequest(email="ANA@EXAMPLE.COM", password="secreto123")

    assert data.email == "ana@example.com"


def test_login_acepta_password_ascii_valida() -> None:
    """Login accepts a valid ASCII password within the bcrypt limit."""
    data = LoginRequest(email="ana@example.com", password="secreto123")

    assert data.password == "secreto123"


def test_login_rechaza_password_vacia() -> None:
    """Login rejects an empty password."""
    with pytest.raises(ValidationError):
        LoginRequest(email="ana@example.com", password="")


def test_login_rechaza_password_mayor_al_limite_bcrypt() -> None:
    """Login rejects passwords longer than the bcrypt maximum."""
    with pytest.raises(ValidationError):
        LoginRequest(email="ana@example.com", password="x" * (BCRYPT_MAX_BYTES + 1))


def test_login_rechaza_40_caracteres_a_con_tilde() -> None:
    """40 accented characters are 80 bytes in UTF-8, over the bcrypt limit."""
    with pytest.raises(ValidationError):
        LoginRequest(email="ana@example.com", password="á" * 40)


def test_login_rechaza_password_utf8_mayor_a_72_bytes() -> None:
    """37 accented characters are 74 bytes in UTF-8, just over the limit."""
    password_74_bytes = "é" * 37
    assert len(password_74_bytes.encode("utf-8")) == 74

    with pytest.raises(ValidationError):
        LoginRequest(email="ana@example.com", password=password_74_bytes)


def test_registro_y_login_comparten_limite_utf8_bcrypt() -> None:
    """RegistroRequest and LoginRequest enforce the exact same 72-byte UTF-8 boundary."""
    password_en_limite = "a" * BCRYPT_MAX_BYTES
    password_excedida = "á" * 40

    assert RegistroRequest(
        email="ana@example.com", password=password_en_limite, rol="cliente"
    ).password == password_en_limite
    assert LoginRequest(
        email="ana@example.com", password=password_en_limite
    ).password == password_en_limite

    with pytest.raises(ValidationError):
        RegistroRequest(email="ana@example.com", password=password_excedida, rol="cliente")
    with pytest.raises(ValidationError):
        LoginRequest(email="ana@example.com", password=password_excedida)


def test_usuario_response_no_expone_el_hash() -> None:
    """The public user schema only exposes the agreed fields."""
    assert set(UsuarioResponse.model_fields) == {"id", "email", "rol", "activo"}


def test_usuario_response_acepta_admin_example_invalid() -> None:
    """Persisted special-use emails like .invalid serialize cleanly."""
    orm_user = SimpleNamespace(
        id=1,
        email="admin@example.invalid",
        rol="administrador",
        activo=True,
    )
    response = UsuarioResponse.model_validate(orm_user)

    assert response.email == "admin@example.invalid"
    assert response.rol == "administrador"


def test_token_response_usa_bearer_por_defecto() -> None:
    """The token type defaults to the contract value."""
    assert TokenResponse(access_token="abc").token_type == "bearer"


def test_settings_acepta_valores_seguros_del_contrato() -> None:
    """Settings accepts defaults aligned with docs/contratos-seguridad.md."""
    cfg = Settings(
        _env_file=None,
        database_url=VALID_DATABASE_URL,
        secret_key=VALID_SECRET_KEY,
        algorithm="HS256",
        access_token_expire_minutes=60,
        rate_limit_login="5/minute",
        rate_limit_registro="3/hour",
    )

    assert cfg.algorithm == "HS256"
    assert cfg.access_token_expire_minutes == 60
    assert cfg.rate_limit_login == "5/minute"
    assert cfg.rate_limit_registro == "3/hour"


@pytest.mark.parametrize("minutes", [0, -10])
def test_settings_rechaza_expiracion_no_positiva(minutes: int) -> None:
    """JWT expiration must be strictly greater than zero minutes."""
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url=VALID_DATABASE_URL,
            secret_key=VALID_SECRET_KEY,
            access_token_expire_minutes=minutes,
        )


@pytest.mark.parametrize("secret", ["", "   ", "corta", " " * 40])
def test_settings_rechaza_secret_key_invalida(secret: str) -> None:
    """SECRET_KEY must be non-empty and meet the minimum length for HS256."""
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url=VALID_DATABASE_URL,
            secret_key=secret,
        )


@pytest.mark.parametrize("algoritmo", ["none", "HS512", "RS256"])
def test_settings_rechaza_algoritmo_distinto_de_hs256(algoritmo: str) -> None:
    """Only HS256 is permitted by the current security contract."""
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url=VALID_DATABASE_URL,
            secret_key=VALID_SECRET_KEY,
            algorithm=algoritmo,
        )


@pytest.mark.parametrize("rate_limit", ["", "0/minute", "5/week", "cinco/minute", "5/minute extra"])
def test_settings_rechaza_formato_rate_limit_invalido(rate_limit: str) -> None:
    """Rate limit settings must match '<positive int>/<second|minute|hour|day>'."""
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url=VALID_DATABASE_URL,
            secret_key=VALID_SECRET_KEY,
            rate_limit_login=rate_limit,
        )


def test_require_role_rechaza_lista_vacia() -> None:
    """Declaring require_role() without roles must fail immediately."""
    with pytest.raises(ValueError):
        require_role()


def test_require_role_rechaza_usuario_inactivo_con_401() -> None:
    """An inactive user cannot pass role authorization."""
    check = require_role("cliente")
    inactive_user = SimpleNamespace(id=1, email="a@example.com", rol="cliente", activo=False)

    with pytest.raises(HTTPException) as exc:
        check(current_user=inactive_user)

    assert exc.value.status_code == 401
    assert exc.value.headers == {"WWW-Authenticate": "Bearer"}


def test_require_role_rechaza_rol_no_autorizado_con_403() -> None:
    """An active user without an allowed role gets 403."""
    check = require_role("administrador")
    client_user = SimpleNamespace(id=2, email="c@example.com", rol="cliente", activo=True)

    with pytest.raises(HTTPException) as exc:
        check(current_user=client_user)

    assert exc.value.status_code == 403


def test_require_role_permite_usuario_activo_con_rol_autorizado() -> None:
    """An active user with an allowed role is returned unchanged."""
    check = require_role("cliente", "profesional")
    client_user = SimpleNamespace(id=3, email="c@example.com", rol="cliente", activo=True)

    assert check(current_user=client_user) is client_user


def test_get_current_user_stub_siempre_responde_401() -> None:
    """The unimplemented stub fails closed with 401 and Bearer header."""
    with pytest.raises(HTTPException) as exc:
        get_current_user(credentials=None, db=None)  # type: ignore[arg-type]

    assert exc.value.status_code == 401
    assert exc.value.headers == {"WWW-Authenticate": "Bearer"}


def test_ensure_owner_sigue_siendo_stub() -> None:
    """ensure_owner must remain an unimplemented contract stub."""
    user = SimpleNamespace(id=1, email="a@example.com", rol="cliente", activo=True)
    with pytest.raises(NotImplementedError):
        ensure_owner(user, owner_id=1)
