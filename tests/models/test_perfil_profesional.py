"""Integrity tests for the PerfilProfesional model (task 3.3).

Run against the isolated PostgreSQL database configured through
``TEST_DATABASE_URL``; each test skips when that variable is unset.
"""

from __future__ import annotations

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import PerfilProfesional
from tests.models.conftest import crear_perfil, crear_servicio, crear_usuario, uniq


def test_perfil_valido_se_inserta(db_session: Session) -> None:
    """A profile linked to one user is persisted."""
    usuario = crear_usuario(db_session, rol="profesional")
    perfil = crear_perfil(db_session, usuario=usuario, nombre=uniq("perfil"))
    assert perfil.id is not None
    assert perfil.usuario is usuario
    assert perfil.presentacion is None
    assert perfil.localidad is None
    assert perfil.telefono is None


def test_usuario_id_invalido_viola_fk(db_session: Session) -> None:
    """usuario_id must reference an existing usuarios row."""
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(
                PerfilProfesional(
                    usuario_id=999_999,
                    nombre=uniq("perfil"),
                    presentacion=None,
                    localidad=None,
                    telefono=None,
                )
            )
            db_session.flush()


def test_dos_perfiles_para_el_mismo_usuario_viola_unicidad(db_session: Session) -> None:
    """SRS 2.2 describes a 1:1 relation; usuario_id is unique in the model."""
    usuario = crear_usuario(db_session, rol="profesional")
    crear_perfil(db_session, usuario=usuario)
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(
                PerfilProfesional(
                    usuario=usuario,
                    nombre=uniq("perfil"),
                    presentacion=None,
                    localidad=None,
                    telefono=None,
                )
            )
            db_session.flush()


@pytest.mark.parametrize("campo", ["usuario_id", "nombre"])
def test_columnas_obligatorias_no_admiten_nulo(db_session: Session, campo: str) -> None:
    """usuario_id and nombre are NOT NULL (guia 2.6)."""
    datos: dict[str, object] = {
        "usuario_id": crear_usuario(db_session).id,
        "nombre": uniq("perfil"),
        "presentacion": None,
        "localidad": None,
        "telefono": None,
    }
    datos[campo] = None
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(PerfilProfesional(**datos))
            db_session.flush()


def test_datos_de_contacto_admiten_nulo(db_session: Session) -> None:
    """presentacion, localidad and telefono are optional (SRS 2.2)."""
    perfil = crear_perfil(
        db_session,
        presentacion=None,
        localidad=None,
        telefono=None,
    )
    assert perfil.presentacion is None
    assert perfil.localidad is None
    assert perfil.telefono is None


def test_relacion_servicios_1_a_n(db_session: Session) -> None:
    """PerfilProfesional offers many services (SRS 2.2)."""
    perfil = crear_perfil(db_session)
    servicio = crear_servicio(db_session, perfil=perfil)
    db_session.flush()
    assert list(perfil.servicios) == [servicio]
    assert servicio.perfil is perfil


def test_eliminar_usuario_referenciado_por_perfil_falla(db_session: Session) -> None:
    """A user referenced by a profile cannot be deleted (FK without cascade)."""
    usuario = crear_usuario(db_session, rol="profesional")
    crear_perfil(db_session, usuario=usuario)
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(usuario)
            db_session.flush()
