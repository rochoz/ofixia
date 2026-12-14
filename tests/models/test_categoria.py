"""Integrity tests for the Categoria model (task 3.3).

Run against the isolated PostgreSQL database configured through
``TEST_DATABASE_URL``; each test skips when that variable is unset.
"""

from __future__ import annotations

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Categoria
from tests.models.conftest import crear_categoria, crear_servicio, uniq


def test_categoria_valida_se_inserta(db_session: Session) -> None:
    """A category with a unique name and an active flag is persisted."""
    categoria = crear_categoria(db_session, nombre=uniq("categoria"), activa=True)
    assert categoria.id is not None
    assert categoria.nombre.startswith("categoria-")
    assert categoria.activa is True


def test_nombre_duplicado_viola_unicidad(db_session: Session) -> None:
    """SRS 2.2 marks Categoria.nombre as unique; duplicates are rejected."""
    nombre = uniq("categoria")
    crear_categoria(db_session, nombre=nombre)
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            crear_categoria(db_session, nombre=nombre)


def test_nombre_nulo_viola_not_null(db_session: Session) -> None:
    """Categoria.nombre cannot be NULL (mapping decision, guia 2.6)."""
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(Categoria(nombre=None, activa=True))
            db_session.flush()


def test_activa_nula_viola_not_null(db_session: Session) -> None:
    """Categoria.activa cannot be NULL (mapping decision, guia 2.6)."""
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(Categoria(nombre=uniq("categoria"), activa=None))
            db_session.flush()


def test_eliminar_categoria_referenciada_falla(db_session: Session) -> None:
    """A category referenced by a service cannot be deleted (FK without cascade)."""
    categoria = crear_categoria(db_session)
    crear_servicio(db_session, categoria=categoria)
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(categoria)
            db_session.flush()


def test_relacion_servicios_1_a_n(db_session: Session) -> None:
    """Categoria exposes its services through the 1:N relationship."""
    categoria = crear_categoria(db_session)
    servicio = crear_servicio(db_session, categoria=categoria)
    db_session.flush()
    assert list(categoria.servicios) == [servicio]
    assert servicio.categoria is categoria
