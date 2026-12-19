"""Router tests for the RF-05 rating lookup of a professional (task 4.6).

They run against the isolated PostgreSQL database configured through
``TEST_DATABASE_URL`` and fail explicitly when that variable is unset.
Authentication is simulated with ``client_as`` (task 2.8); it does not
validate real JWTs.

The endpoint is read-only and open to every authenticated role, so the tests
build explicit fixture data per professional instead of asserting on a global
list: the test database also contains the rows other tests insert.
"""

from __future__ import annotations

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import PerfilProfesional
from tests.models.conftest import (
    crear_perfil,
    crear_servicio,
    crear_solicitud,
    crear_valoracion,
)

RESPONSE_KEYS = {"puntaje", "comentario", "fecha"}


def url(perfil_id: int | str) -> str:
    return f"/perfiles/{perfil_id}/valoraciones"


def perfil_con_valoraciones(
    db: Session,
    *,
    puntajes: tuple[int, ...] = (5,),
    comentarios: tuple[str | None, ...] = (),
) -> PerfilProfesional:
    """Insert a professional with one rating per score (same professional)."""
    perfil = crear_perfil(db)
    for index, puntaje in enumerate(puntajes):
        servicio = crear_servicio(db, perfil=perfil)
        solicitud = crear_solicitud(db, servicio=servicio, estado="finalizada")
        comentario = comentarios[index] if index < len(comentarios) else "Buen trabajo"
        crear_valoracion(
            db, solicitud=solicitud, puntaje=puntaje, comentario=comentario
        )
    return perfil


def perfil_sin_valoraciones(db: Session) -> PerfilProfesional:
    """Insert a professional with a service but without any rating."""
    perfil = crear_perfil(db)
    crear_servicio(db, perfil=perfil)
    return perfil


# ---------------------------------------------------------------------------
# GET /perfiles/{id}/valoraciones — authentication and roles
# ---------------------------------------------------------------------------


def test_get_sin_token_devuelve_401(client: TestClient) -> None:
    """RF-05: the lookup is restricted to authenticated users."""
    response = client.get(url(1))

    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


@pytest.mark.parametrize("rol", ["cliente", "profesional", "administrador"])
def test_get_cualquier_rol_autenticado_devuelve_200(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    rol: str,
) -> None:
    """RF-05: any authenticated role can read the ratings (security matrix)."""
    perfil = perfil_con_valoraciones(db_session)

    client_as(rol)
    response = client_with_db.get(url(perfil.id))

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert set(body[0].keys()) == RESPONSE_KEYS
    assert body[0]["puntaje"] == 5


# ---------------------------------------------------------------------------
# GET /perfiles/{id}/valoraciones — payload
# ---------------------------------------------------------------------------


def test_respuesta_contiene_puntaje_comentario_y_fecha(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Roadmap 6.3: the response carries score, comment and date, nothing else."""
    perfil = perfil_con_valoraciones(
        db_session, puntajes=(4,), comentarios=("Trabajo prolijo",)
    )

    client_as("cliente")
    response = client_with_db.get(url(perfil.id))

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert set(body[0].keys()) == RESPONSE_KEYS
    assert body[0]["puntaje"] == 4
    assert body[0]["comentario"] == "Trabajo prolijo"
    assert isinstance(body[0]["fecha"], str)


def test_comentario_nulo_se_devuelve_null(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """A rating without comment answers ``comentario: null``."""
    perfil = perfil_con_valoraciones(db_session, puntajes=(3,), comentarios=(None,))

    client_as("cliente")
    response = client_with_db.get(url(perfil.id))

    assert response.status_code == 200
    assert response.json()[0]["comentario"] is None


def test_devuelve_las_valoraciones_en_orden_de_creacion(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Ratings keep a deterministic order (ascending id / creation order)."""
    perfil = perfil_con_valoraciones(db_session, puntajes=(1, 5, 3))

    client_as("cliente")
    response = client_with_db.get(url(perfil.id))

    assert response.status_code == 200
    assert [item["puntaje"] for item in response.json()] == [1, 5, 3]


# ---------------------------------------------------------------------------
# GET /perfiles/{id}/valoraciones — only the requested professional
# ---------------------------------------------------------------------------


def test_devuelve_solo_las_valoraciones_del_profesional_pedido(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Roadmap 6.3: only the ratings of the requested professional."""
    perfil_a = perfil_con_valoraciones(
        db_session, puntajes=(5, 2), comentarios=("Uno", "Dos")
    )
    perfil_b = perfil_con_valoraciones(db_session, puntajes=(1,))

    client_as("cliente")
    response_a = client_with_db.get(url(perfil_a.id))
    response_b = client_with_db.get(url(perfil_b.id))

    assert response_a.status_code == 200
    assert response_b.status_code == 200
    assert [item["puntaje"] for item in response_a.json()] == [5, 2]
    assert [item["puntaje"] for item in response_b.json()] == [1]


def test_perfil_sin_valoraciones_devuelve_lista_vacia(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """An existing professional without ratings answers 200 with []."""
    perfil = perfil_sin_valoraciones(db_session)

    client_as("cliente")
    response = client_with_db.get(url(perfil.id))

    assert response.status_code == 200
    assert response.json() == []


# ---------------------------------------------------------------------------
# GET /perfiles/{id}/valoraciones — missing or invalid profile id
# ---------------------------------------------------------------------------


def test_perfil_inexistente_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
) -> None:
    """A profile that does not exist answers 404 with the agreed detail."""
    client_as("cliente")
    response = client_with_db.get(url(999999))

    assert response.status_code == 404
    assert response.json()["detail"] == "Perfil no encontrado"


@pytest.mark.parametrize("perfil_id", ["abc", "1.5"])
def test_perfil_id_no_numerico_devuelve_422(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    perfil_id: str,
) -> None:
    """A non-integer path segment is rejected with the standard 422."""
    client_as("cliente")
    response = client_with_db.get(url(perfil_id))

    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)


def test_valoraciones_no_exponen_ids_de_solicitud(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """The payload never exposes internal valuation or request identifiers."""
    perfil = perfil_con_valoraciones(db_session, puntajes=(5,))

    client_as("cliente")
    body = client_with_db.get(url(perfil.id)).json()

    assert set(body[0].keys()) == RESPONSE_KEYS
    assert "id" not in body[0]
    assert "solicitud_id" not in body[0]
