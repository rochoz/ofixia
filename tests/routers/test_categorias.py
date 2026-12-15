"""Router tests for Category RF-02 (task 3.5).

They run against the isolated PostgreSQL database configured through
``TEST_DATABASE_URL`` and skip when that variable is unset. Authentication is
simulated with ``client_as`` (task 2.8); it does not validate real JWTs.
"""

from __future__ import annotations

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Categoria
from tests.conftest import SimulatedUser

CATEGORIA_SEED = "Electricidad"


def test_post_sin_token_devuelve_401(client: TestClient) -> None:
    """The stub get_current_user fails closed before any role check."""
    response = client.post("/categorias", json={"nombre": "Sin token"})
    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


@pytest.mark.parametrize("rol", ["cliente", "profesional"])
def test_post_rol_no_administrador_devuelve_403(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    rol: str,
) -> None:
    """RF-02: only administrador creates categories; other roles get 403."""
    client_as(rol)
    response = client_with_db.post("/categorias", json={"nombre": f"Rol {rol}"})
    assert response.status_code == 403
    assert response.json() == {"detail": "No tenés permisos para esta acción"}


def test_post_como_admin_crea_categoria(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
) -> None:
    """An administrator creates an enabled category (201 + body)."""
    client_as("administrador")
    response = client_with_db.post("/categorias", json={"nombre": "  Albañilería  "})
    assert response.status_code == 201
    body = response.json()
    assert body["id"] > 0
    assert body["nombre"] == "Albañilería"
    assert body["activa"] is True


@pytest.mark.parametrize("nombre", [CATEGORIA_SEED, None])
def test_post_nombre_duplicado_devuelve_409(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    nombre: str | None,
) -> None:
    """The unique name rule answers 409, against the seed and against own data."""
    client_as("administrador")
    if nombre is None:
        assert (
            client_with_db.post(
                "/categorias", json={"nombre": "Duplicable"}
            ).status_code
            == 201
        )
        nombre = "Duplicable"
    response = client_with_db.post("/categorias", json={"nombre": nombre})
    assert response.status_code == 409
    assert response.json() == {"detail": "Ya existe una categoría con ese nombre"}


@pytest.mark.parametrize(
    "payload",
    [
        {"nombre": "   "},
        {"nombre": ""},
        {"nombre": "Extra", "activa": True},
        {},
    ],
)
def test_post_payload_invalido_devuelve_422(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    payload: dict[str, object],
) -> None:
    """Blank, empty or extra-field bodies are rejected by schema validation."""
    client_as("administrador")
    response = client_with_db.post("/categorias", json=payload)
    assert response.status_code == 422


def test_patch_sin_token_devuelve_401(client: TestClient) -> None:
    """PATCH also fails closed without credentials."""
    response = client.patch("/categorias/1", json={"nombre": "Sin token"})
    assert response.status_code == 401


@pytest.mark.parametrize("rol", ["cliente", "profesional"])
def test_patch_rol_no_administrador_devuelve_403(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    rol: str,
) -> None:
    """RF-02: only administrador edits categories; other roles get 403."""
    client_as(rol)
    response = client_with_db.patch("/categorias/1", json={"nombre": "Ajeno"})
    assert response.status_code == 403


def test_patch_como_admin_renombra(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
) -> None:
    """An administrator renames a category (200 + updated body)."""
    client_as("administrador")
    creado = client_with_db.post("/categorias", json={"nombre": "Nombre previo"})
    categoria_id = creado.json()["id"]
    response = client_with_db.patch(
        f"/categorias/{categoria_id}",
        json={"nombre": "Nombre nuevo"},
    )
    assert response.status_code == 200
    assert response.json()["nombre"] == "Nombre nuevo"
    assert response.json()["activa"] is True


def test_patch_desactiva_categoria(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
) -> None:
    """Deactivation sets activa=false without deleting the row (RF-02)."""
    client_as("administrador")
    creado = client_with_db.post("/categorias", json={"nombre": "Por desactivar"})
    categoria_id = creado.json()["id"]
    response = client_with_db.patch(
        f"/categorias/{categoria_id}", json={"activa": False}
    )
    assert response.status_code == 200
    assert response.json()["activa"] is False
    assert response.json()["nombre"] == "Por desactivar"
    listado = client_with_db.get("/categorias").json()
    assert any(
        item["id"] == categoria_id and item["activa"] is False for item in listado
    )


def test_patch_id_inexistente_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
) -> None:
    """Editing a missing category answers 404 (contract section E.3)."""
    client_as("administrador")
    response = client_with_db.patch("/categorias/999999", json={"activa": False})
    assert response.status_code == 404
    assert response.json() == {"detail": "Categoría no encontrada"}


@pytest.mark.parametrize(
    "payload",
    [{}, {"activa": True}, {"nombre": "  "}],
)
def test_patch_payload_invalido_devuelve_422(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    payload: dict[str, object],
) -> None:
    """Empty bodies, reactivation attempts and blank names are rejected."""
    client_as("administrador")
    creado = client_with_db.post("/categorias", json={"nombre": "Objeto 422"})
    categoria_id = creado.json()["id"]
    response = client_with_db.patch(f"/categorias/{categoria_id}", json=payload)
    assert response.status_code == 422


def test_patch_nombre_duplicado_devuelve_409(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
) -> None:
    """Renaming onto an existing name also respects the unique constraint."""
    client_as("administrador")
    primera = client_with_db.post("/categorias", json={"nombre": "Unica"})
    assert primera.status_code == 201
    segunda = client_with_db.post("/categorias", json={"nombre": "Otra"})
    assert segunda.status_code == 201
    response = client_with_db.patch(
        f"/categorias/{segunda.json()['id']}",
        json={"nombre": "Unica"},
    )
    assert response.status_code == 409
    assert response.json() == {"detail": "Ya existe una categoría con ese nombre"}


def test_get_sin_token_devuelve_401(client: TestClient) -> None:
    """The listing requires authentication (decision A3, provisional)."""
    response = client.get("/categorias")
    assert response.status_code == 401


@pytest.mark.parametrize("rol", ["administrador", "profesional", "cliente"])
def test_get_devuelve_listado_completo(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    rol: str,
) -> None:
    """Any authenticated role sees all categories, including inactive ones."""
    client_as("administrador")
    creada = client_with_db.post("/categorias", json={"nombre": "Oculta al listado"})
    assert creada.status_code == 201
    desactivada = client_with_db.patch(
        f"/categorias/{creada.json()['id']}",
        json={"activa": False},
    )
    assert desactivada.status_code == 200

    client_as(rol)
    response = client_with_db.get("/categorias")
    assert response.status_code == 200
    body = response.json()
    nombres = [item["nombre"] for item in body]
    assert CATEGORIA_SEED in nombres
    assert "Oculta al listado" in nombres
    oculta = next(item for item in body if item["nombre"] == "Oculta al listado")
    assert oculta["activa"] is False


def test_usuario_inactivo_devuelve_401(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
) -> None:
    """require_role rejects deactivated accounts with 401 before the role check."""
    inactivo = SimulatedUser(
        id=9,
        email="inactivo@test.invalid",
        rol="administrador",
        activo=False,
    )
    client_as("administrador", usuario=inactivo)
    response = client_with_db.post("/categorias", json={"nombre": "Inactivo"})
    assert response.status_code == 401


def test_patch_renombra_y_desactiva_en_una_sola_solicitud(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """PATCH can rename and deactivate an active category in one request."""
    client_as("administrador")
    creada = client_with_db.post(
        "/categorias", json={"nombre": "Nombre original activo"}
    )
    assert creada.status_code == 201
    categoria_id = creada.json()["id"]

    response = client_with_db.patch(
        f"/categorias/{categoria_id}",
        json={"nombre": "Nombre renombrado inactivo", "activa": False},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == categoria_id
    assert body["nombre"] == "Nombre renombrado inactivo"
    assert body["activa"] is False

    persistida = db_session.get(Categoria, categoria_id)
    assert persistida is not None
    assert persistida.nombre == "Nombre renombrado inactivo"
    assert persistida.activa is False


def test_patch_desactivar_categoria_ya_inactiva_es_idempotente(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Deactivating an already inactive category returns 200 and keeps state."""
    client_as("administrador")
    creada = client_with_db.post("/categorias", json={"nombre": "Ya inactiva"})
    assert creada.status_code == 201
    categoria_id = creada.json()["id"]

    primer_desactivado = client_with_db.patch(
        f"/categorias/{categoria_id}", json={"activa": False}
    )
    assert primer_desactivado.status_code == 200
    assert primer_desactivado.json()["activa"] is False

    response = client_with_db.patch(
        f"/categorias/{categoria_id}", json={"activa": False}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == categoria_id
    assert body["nombre"] == "Ya inactiva"
    assert body["activa"] is False

    persistida = db_session.get(Categoria, categoria_id)
    assert persistida is not None
    assert persistida.nombre == "Ya inactiva"
    assert persistida.activa is False
