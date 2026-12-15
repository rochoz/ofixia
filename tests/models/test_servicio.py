"""Integrity tests for the Servicio model (task 3.3).

Run against the isolated PostgreSQL database configured through
``TEST_DATABASE_URL``; each test skips when that variable is unset.
"""

from __future__ import annotations

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Servicio
from tests.models.conftest import (
    crear_categoria,
    crear_perfil,
    crear_servicio,
    crear_solicitud,
    uniq,
)


def test_servicio_valido_se_inserta(db_session: Session) -> None:
    """A service with a profile and a category is persisted."""
    servicio = crear_servicio(db_session)
    assert servicio.id is not None
    assert servicio.activo is True
    assert servicio.condiciones is None


def test_perfil_id_invalido_viola_fk(db_session: Session) -> None:
    """perfil_id must reference an existing perfiles_profesionales row."""
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(
                Servicio(
                    perfil_id=999_999,
                    categoria_id=crear_categoria(db_session).id,
                    titulo=uniq("titulo"),
                    descripcion=uniq("descripcion"),
                    condiciones=None,
                    activo=True,
                )
            )
            db_session.flush()


def test_categoria_id_invalido_viola_fk(db_session: Session) -> None:
    """categoria_id must reference an existing categorias row."""
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(
                Servicio(
                    perfil_id=crear_perfil(db_session).id,
                    categoria_id=999_999,
                    titulo=uniq("titulo"),
                    descripcion=uniq("descripcion"),
                    condiciones=None,
                    activo=True,
                )
            )
            db_session.flush()


@pytest.mark.parametrize("campo", ["perfil_id", "categoria_id"])
def test_fk_obligatorias_no_admiten_nulo(db_session: Session, campo: str) -> None:
    """RF-04 requires every service in one category owned by one profile."""
    datos: dict[str, object] = {
        "perfil_id": crear_perfil(db_session).id,
        "categoria_id": crear_categoria(db_session).id,
        "titulo": uniq("titulo"),
        "descripcion": uniq("descripcion"),
        "condiciones": None,
        "activo": True,
    }
    datos[campo] = None
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(Servicio(**datos))
            db_session.flush()


@pytest.mark.parametrize("campo", ["titulo", "descripcion", "activo"])
def test_columnas_obligatorias_no_admiten_nulo(db_session: Session, campo: str) -> None:
    """titulo, descripcion and activo are NOT NULL per mapping decision 2.6."""
    datos: dict[str, object] = {
        "perfil_id": crear_perfil(db_session).id,
        "categoria_id": crear_categoria(db_session).id,
        "titulo": uniq("titulo"),
        "descripcion": uniq("descripcion"),
        "condiciones": None,
        "activo": True,
    }
    datos[campo] = None
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(Servicio(**datos))
            db_session.flush()


def test_condiciones_admite_nulo(db_session: Session) -> None:
    """Servicio.condiciones is optional (SRS 2.2 lists it without extra rules)."""
    servicio = crear_servicio(db_session, condiciones=None)
    assert servicio.condiciones is None


def test_eliminar_perfil_referenciado_falla(db_session: Session) -> None:
    """A profile referenced by a service cannot be deleted (FK without cascade)."""
    perfil = crear_perfil(db_session)
    crear_servicio(db_session, perfil=perfil)
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(perfil)
            db_session.flush()


def test_eliminar_categoria_referenciada_falla(db_session: Session) -> None:
    """A category referenced by a service cannot be deleted (FK without cascade)."""
    categoria = crear_categoria(db_session)
    crear_servicio(db_session, categoria=categoria)
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(categoria)
            db_session.flush()


def test_relaciones_perfil_categoria_y_solicitudes(db_session: Session) -> None:
    """Servicio exposes profile, category and requests relationships (SRS 2.2)."""
    perfil = crear_perfil(db_session)
    categoria = crear_categoria(db_session)
    servicio = crear_servicio(db_session, perfil=perfil, categoria=categoria)
    solicitud = crear_solicitud(db_session, servicio=servicio)
    db_session.flush()
    assert servicio.perfil is perfil
    assert servicio.categoria is categoria
    assert list(servicio.solicitudes) == [solicitud]
