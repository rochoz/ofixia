"""Integrity tests for the Valoracion model (task 3.3).

Run against the isolated PostgreSQL database configured through
``TEST_DATABASE_URL``; each test skips when that variable is unset.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Valoracion
from tests.models.conftest import crear_solicitud, crear_valoracion, uniq


def test_valoracion_valida_se_inserta(db_session: Session) -> None:
    """A rating of 1..5 for an own finished request is persisted (RF-09)."""
    solicitud = crear_solicitud(db_session, estado="finalizada")
    valoracion = crear_valoracion(
        db_session,
        solicitud=solicitud,
        puntaje=4,
        comentario=uniq("comentario"),
    )
    assert valoracion.id is not None
    assert valoracion.puntaje == 4
    assert valoracion.fecha is not None
    assert valoracion.solicitud is solicitud


@pytest.mark.parametrize("puntaje", [0, 6, -1])
def test_puntaje_fuera_de_rango_viola_check(db_session: Session, puntaje: int) -> None:
    """SRS RF-09 restricts puntaje to the 1..5 range via CHECK constraint."""
    solicitud = crear_solicitud(db_session, estado="finalizada")
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(
                Valoracion(
                    solicitud=solicitud,
                    puntaje=puntaje,
                    comentario=None,
                    fecha=datetime.now(timezone.utc),
                )
            )
            db_session.flush()


@pytest.mark.parametrize("puntaje", [1, 5])
def test_puntaje_en_limites_validos_se_persiste(
    db_session: Session, puntaje: int
) -> None:
    """Boundary scores 1 and 5 are valid for a finished request (RF-09)."""
    solicitud = crear_solicitud(db_session, estado="finalizada")
    valoracion = crear_valoracion(
        db_session,
        solicitud=solicitud,
        puntaje=puntaje,
        comentario=uniq("comentario"),
    )
    assert valoracion.id is not None
    assert valoracion.puntaje == puntaje
    assert valoracion.solicitud is solicitud


def test_dos_valoraciones_misma_solicitud_viola_unicidad(db_session: Session) -> None:
    """SRS 2.2 cardinality is 1:0..1; solicitud_id is unique in the model."""
    solicitud = crear_solicitud(db_session, estado="finalizada")
    crear_valoracion(db_session, solicitud=solicitud)
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(
                Valoracion(
                    solicitud=solicitud,
                    puntaje=3,
                    comentario=None,
                    fecha=datetime.now(timezone.utc),
                )
            )
            db_session.flush()


def test_solicitud_id_invalido_viola_fk(db_session: Session) -> None:
    """solicitud_id must reference an existing solicitudes row."""
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(
                Valoracion(
                    solicitud_id=999_999,
                    puntaje=5,
                    comentario=None,
                    fecha=datetime.now(timezone.utc),
                )
            )
            db_session.flush()


@pytest.mark.parametrize("campo", ["solicitud_id", "puntaje", "fecha"])
def test_columnas_obligatorias_no_admiten_nulo(db_session: Session, campo: str) -> None:
    """solicitud_id, puntaje and fecha are NOT NULL (guia 2.6)."""
    datos: dict[str, object] = {
        "solicitud_id": crear_solicitud(db_session, estado="finalizada").id,
        "puntaje": 5,
        "comentario": None,
        "fecha": datetime.now(timezone.utc),
    }
    datos[campo] = None
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(Valoracion(**datos))
            db_session.flush()


def test_comentario_admite_nulo(db_session: Session) -> None:
    """Valoracion.comentario is optional (SRS 2.2)."""
    solicitud = crear_solicitud(db_session, estado="finalizada")
    valoracion = crear_valoracion(db_session, solicitud=solicitud, comentario=None)
    assert valoracion.comentario is None


def test_eliminar_solicitud_referenciada_falla(db_session: Session) -> None:
    """A request referenced by a rating cannot be deleted (FK without cascade)."""
    solicitud = crear_solicitud(db_session, estado="finalizada")
    crear_valoracion(db_session, solicitud=solicitud)
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.delete(solicitud)
            db_session.flush()
