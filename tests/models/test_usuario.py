"""Integrity tests for the Usuario model (task 3.3).

Run against the isolated PostgreSQL database configured through
``TEST_DATABASE_URL``; each test skips when that variable is unset.
"""

from __future__ import annotations

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Usuario
from tests.models.conftest import crear_perfil, crear_solicitud, crear_usuario, uniq


def test_usuario_valido_se_inserta(db_session: Session) -> None:
    """A user with unique email and role is persisted."""
    usuario = crear_usuario(db_session, rol="profesional")
    assert usuario.id is not None
    assert usuario.email.endswith("@test.invalid")
    assert usuario.rol == "profesional"
    assert usuario.activo is True


def test_email_duplicado_viola_unicidad(db_session: Session) -> None:
    """SRS 2.2 marks Usuario.email as unique; duplicates are rejected."""
    email = f"{uniq('usuario')}@test.invalid"
    crear_usuario(db_session, email=email)
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            crear_usuario(db_session, email=email)


@pytest.mark.parametrize("campo", ["email", "password_hash", "rol", "activo"])
def test_columnas_obligatorias_no_admiten_nulo(db_session: Session, campo: str) -> None:
    """identity, credentials, role and active flag are NOT NULL (guia 2.6)."""
    datos: dict[str, object] = {
        "email": f"{uniq('usuario')}@test.invalid",
        "password_hash": uniq("hash"),
        "rol": "cliente",
        "activo": True,
    }
    datos[campo] = None
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(Usuario(**datos))
            db_session.flush()


def test_relacion_perfil_y_solicitudes(db_session: Session) -> None:
    """Usuario exposes its optional profile and its requests (SRS 2.2)."""
    usuario = crear_usuario(db_session, rol="profesional")
    perfil = crear_perfil(db_session, usuario=usuario)
    solicitud = crear_solicitud(db_session, cliente=usuario)
    db_session.flush()
    assert usuario.perfil_profesional is perfil
    assert list(usuario.solicitudes) == [solicitud]


def test_usuario_sin_perfil_es_valido(db_session: Session) -> None:
    """Participation of Usuario in the 1:1 relation is 0..1 (contratos 2.5)."""
    usuario = crear_usuario(db_session)
    db_session.flush()
    assert usuario.perfil_profesional is None
