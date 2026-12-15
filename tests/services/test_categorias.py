"""Service tests for category domain operations.

These tests use the isolated PostgreSQL test database through ``db_session``.
"""

from __future__ import annotations

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.services.categorias import (
    CategoriaNombreDuplicadoError,
    create_categoria,
)


def test_create_categoria_propaga_integrity_error_no_relacionado_con_unicidad(
    db_session: Session,
) -> None:
    """A NOT NULL violation is rolled back and propagated as IntegrityError."""
    with pytest.raises(IntegrityError) as exc_info:
        create_categoria(db_session, nombre=None)  # type: ignore[arg-type]

    assert not isinstance(exc_info.value, CategoriaNombreDuplicadoError)


def test_create_categoria_permite_reutilizar_sesion_tras_duplicado(
    db_session: Session,
) -> None:
    """After a duplicate-name conflict, the same session can still create data."""
    creada = create_categoria(db_session, nombre="Categoria original")
    assert creada.id > 0

    with pytest.raises(CategoriaNombreDuplicadoError):
        create_categoria(db_session, nombre="Categoria original")

    creada_despues = create_categoria(db_session, nombre="Categoria distinta")

    assert creada_despues.id > 0
    assert creada_despues.nombre == "Categoria distinta"
