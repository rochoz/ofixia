"""Router tests for the RF-05 service search (task 4.9).

They run against the isolated PostgreSQL database configured through
``TEST_DATABASE_URL`` and fail explicitly when that variable is unset.
Authentication is simulated with ``client_as`` (task 2.8); it does not
validate real JWTs.

The endpoint is read-only and open to every authenticated role, so the tests
always look for specific service ids instead of asserting on the whole list:
the test database also contains the categories seeded by migration
``20261212_01``.
"""

from __future__ import annotations

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy.orm import Session

from app.models import Categoria, Servicio
from tests.models.conftest import crear_categoria, crear_perfil, crear_servicio

RESPONSE_KEYS = {
    "id",
    "categoria_id",
    "titulo",
    "descripcion",
    "condiciones",
    "activo",
}


def _ids(response: Response) -> set[int]:
    """Assert a successful search payload and return the listed service ids."""
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, list)
    for item in body:
        assert set(item.keys()) == RESPONSE_KEYS
    return {item["id"] for item in body}


def _servicio(
    db: Session,
    *,
    localidad: str | None = None,
    categoria: Categoria | None = None,
    activo: bool = True,
) -> Servicio:
    """Insert a service on a fresh professional profile with the given data."""
    perfil = crear_perfil(db, localidad=localidad)
    return crear_servicio(
        db,
        perfil=perfil,
        categoria=categoria or crear_categoria(db),
        activo=activo,
    )


# ---------------------------------------------------------------------------
# GET /servicios — authentication and roles
# ---------------------------------------------------------------------------


def test_get_sin_token_devuelve_401(client: TestClient) -> None:
    """RF-05: the search is restricted to authenticated users."""
    response = client.get("/servicios")
    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


@pytest.mark.parametrize("rol", ["cliente", "profesional", "administrador"])
def test_get_cualquier_rol_autenticado_devuelve_200(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    rol: str,
) -> None:
    """RF-05: any authenticated role can search (security contract, matrix)."""
    servicio = _servicio(db_session, localidad="Posadas")

    client_as(rol)
    ids = _ids(client_with_db.get("/servicios"))

    assert servicio.id in ids


# ---------------------------------------------------------------------------
# GET /servicios — filters
# ---------------------------------------------------------------------------


def test_get_excluye_servicios_inactivos(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Roadmap 4.9: only active services are listed."""
    activo = _servicio(db_session, localidad="Posadas")
    inactivo = _servicio(db_session, localidad="Posadas", activo=False)

    client_as("cliente")
    ids = _ids(client_with_db.get("/servicios"))

    assert activo.id in ids
    assert inactivo.id not in ids


def test_get_filtra_por_categoria(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """The category filter narrows the result to that category."""
    categoria_a = crear_categoria(db_session)
    categoria_b = crear_categoria(db_session)
    en_a = _servicio(db_session, localidad="Posadas", categoria=categoria_a)
    en_b = _servicio(db_session, localidad="Posadas", categoria=categoria_b)

    client_as("cliente")
    response = client_with_db.get("/servicios", params={"categoria_id": categoria_a.id})
    ids = _ids(response)

    assert en_a.id in ids
    assert en_b.id not in ids
    assert {item["categoria_id"] for item in response.json()} == {categoria_a.id}


def test_get_filtra_por_localidad_sin_distinguir_mayusculas(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """The locality filter compares the profile text ignoring case."""
    posadas = _servicio(db_session, localidad="Posadas")
    obera = _servicio(db_session, localidad="Oberá")

    client_as("cliente")
    ids_posadas = _ids(
        client_with_db.get("/servicios", params={"localidad": "POSADAS"})
    )
    ids_obera = _ids(client_with_db.get("/servicios", params={"localidad": "OBERÁ"}))

    assert posadas.id in ids_posadas
    assert obera.id not in ids_posadas
    assert obera.id in ids_obera
    assert posadas.id not in ids_obera


def test_get_localidad_con_espacios_extremos_se_recorta(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Surrounding whitespace in the filter is trimmed before comparing."""
    servicio = _servicio(db_session, localidad="Posadas")
    otro = _servicio(db_session, localidad="Oberá")

    client_as("cliente")
    ids = _ids(client_with_db.get("/servicios", params={"localidad": "  posadas  "}))

    assert servicio.id in ids
    assert otro.id not in ids


def test_get_filtros_combinados_categoria_y_localidad(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Roadmap 4.9 'listo cuando': both filters combine (AND)."""
    categoria_a = crear_categoria(db_session)
    categoria_b = crear_categoria(db_session)
    coincide = _servicio(db_session, localidad="Posadas", categoria=categoria_a)
    otra_localidad = _servicio(db_session, localidad="Oberá", categoria=categoria_a)
    otra_categoria = _servicio(db_session, localidad="Posadas", categoria=categoria_b)

    client_as("cliente")
    ids = _ids(
        client_with_db.get(
            "/servicios",
            params={"categoria_id": categoria_a.id, "localidad": "posadas"},
        )
    )

    assert coincide.id in ids
    assert otra_localidad.id not in ids
    assert otra_categoria.id not in ids


def test_get_perfil_sin_localidad_no_coincide_con_el_filtro(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """A null profile locality never matches an explicit locality filter."""
    sin_localidad = _servicio(db_session, localidad=None)
    con_localidad = _servicio(db_session, localidad="Posadas")

    client_as("cliente")
    ids = _ids(client_with_db.get("/servicios", params={"localidad": "posadas"}))

    assert sin_localidad.id not in ids
    assert con_localidad.id in ids


def test_get_servicio_en_categoria_inactiva_se_muestra(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Active services of an inactive category are still listed.

    No source defines an automatic hiding rule for that case
    (``docs/contrato-categoria.md``, pending decision A2), so the search only
    excludes inactive services.
    """
    inactiva = crear_categoria(db_session, activa=False)
    servicio = _servicio(db_session, localidad="Posadas", categoria=inactiva)

    client_as("cliente")
    ids = _ids(client_with_db.get("/servicios", params={"localidad": "posadas"}))

    assert servicio.id in ids


def test_get_categoria_inexistente_devuelve_lista_vacia(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
) -> None:
    """A missing category is a filter without matches, not a 404 resource."""
    client_as("cliente")
    response = client_with_db.get("/servicios", params={"categoria_id": 999999})

    assert response.status_code == 200
    assert response.json() == []


def test_get_localidad_sin_coincidencias_devuelve_lista_vacia(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """No match answers 200 with an empty list, never a 404."""
    _servicio(db_session, localidad="Oberá")

    client_as("cliente")
    response = client_with_db.get("/servicios", params={"localidad": "Posadas"})

    assert response.status_code == 200
    assert response.json() == []


# ---------------------------------------------------------------------------
# GET /servicios — invalid query parameters
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "params",
    [
        {"categoria_id": 0},
        {"categoria_id": "abc"},
        {"localidad": "   "},
    ],
)
def test_get_parametros_invalidos_devuelven_422(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    params: dict[str, object],
) -> None:
    """Non-positive ids, non-numeric ids and blank localities are rejected."""
    client_as("cliente")
    response = client_with_db.get("/servicios", params=params)

    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)
