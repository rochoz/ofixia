"""Router tests for Service RF-04 (tasks 3.10 and 4.4).

They run against the isolated PostgreSQL database configured through
``TEST_DATABASE_URL`` and fail explicitly when that variable is unset.
Authentication is simulated with ``client_as`` (task 2.8); it does not
validate real JWTs.

Ownership is exercised with two different professionals: the caller's profile
is always resolved from the simulated user id, never from the request body.
"""

from __future__ import annotations

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Servicio, Usuario
from tests.conftest import SimulatedUser
from tests.models.conftest import crear_categoria, crear_perfil, crear_usuario

RESPONSE_KEYS = {
    "id",
    "categoria_id",
    "titulo",
    "descripcion",
    "condiciones",
    "activo",
}


def _servicio_de_otro_profesional(db: Session, *, activo: bool = True) -> Servicio:
    """Insert a service owned by a professional with an active profile."""
    usuario = crear_usuario(db, rol="profesional", activo=activo)
    crear_perfil(db, usuario=usuario)
    categoria = crear_categoria(db)
    servicio = Servicio(
        perfil=usuario.perfil_profesional,
        categoria=categoria,
        titulo="Servicio existente",
        descripcion="Descripción existente",
        condiciones=None,
        activo=True,
    )
    db.add(servicio)
    db.flush()
    return servicio


def _crear_profesional_con_perfil(db: Session) -> Usuario:
    """Insert an active professional with its own profile and return it."""
    usuario = crear_usuario(db, rol="profesional")
    crear_perfil(db, usuario=usuario)
    return usuario


def _como_profesional(
    client_as: Callable[..., TestClient],
    usuario: Usuario,
) -> TestClient:
    """Simulate the given usuario as an authenticated professional."""
    return client_as(
        "profesional",
        usuario=SimulatedUser(
            id=usuario.id,
            email=usuario.email,
            rol="profesional",
            activo=usuario.activo,
        ),
    )


def _payload(**overrides: object) -> dict[str, object]:
    """Build a POST body; ``overrides`` replaces or adds fields."""
    payload: dict[str, object] = {
        "titulo": "Arreglo de enchufes",
        "descripcion": "Cambio de tomacorrientes y revisión de tablero",
        "categoria_id": 1,
    }
    payload.update(overrides)
    return payload


# ---------------------------------------------------------------------------
# POST /servicios — publish
# ---------------------------------------------------------------------------


def test_post_sin_token_devuelve_401(client: TestClient) -> None:
    """The stub get_current_user fails closed before any role check."""
    response = client.post("/servicios", json=_payload())
    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


@pytest.mark.parametrize("rol", ["cliente", "administrador"])
def test_post_rol_no_profesional_devuelve_403(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    rol: str,
) -> None:
    """RF-04: only professionals publish services; other roles get 403."""
    client_as(rol)
    response = client_with_db.post("/servicios", json=_payload())
    assert response.status_code == 403
    assert response.json() == {"detail": "No tenés permisos para esta acción"}


def test_post_como_profesional_crea_servicio_activo(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """A professional publishes on its own profile (201 + persisted row)."""
    usuario = _crear_profesional_con_perfil(db_session)
    categoria = crear_categoria(db_session)
    perfil_id = usuario.perfil_profesional.id

    _como_profesional(client_as, usuario)
    response = client_with_db.post(
        "/servicios",
        json=_payload(
            categoria_id=categoria.id,
            titulo="  Arreglo de enchufes  ",
            condiciones="Garantía de 30 días",
        ),
    )

    assert response.status_code == 201
    body = response.json()
    assert set(body.keys()) == RESPONSE_KEYS
    assert body["id"] > 0
    assert body["categoria_id"] == categoria.id
    assert body["titulo"] == "Arreglo de enchufes"
    assert body["condiciones"] == "Garantía de 30 días"
    assert body["activo"] is True

    persistido = db_session.get(Servicio, body["id"])
    assert persistido is not None
    assert persistido.perfil_id == perfil_id
    assert persistido.perfil.usuario_id == usuario.id
    assert persistido.activo is True


def test_post_profesional_sin_perfil_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """A professional without a profile cannot publish (profile resolved server-side)."""
    usuario = crear_usuario(db_session, rol="profesional")
    categoria = crear_categoria(db_session)

    _como_profesional(client_as, usuario)
    response = client_with_db.post(
        "/servicios", json=_payload(categoria_id=categoria.id)
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Perfil profesional no encontrado"}


def test_post_categoria_inexistente_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Publishing against a missing category answers 404."""
    usuario = _crear_profesional_con_perfil(db_session)

    _como_profesional(client_as, usuario)
    response = client_with_db.post("/servicios", json=_payload(categoria_id=999999))

    assert response.status_code == 404
    assert response.json() == {"detail": "Categoría no encontrada"}


def test_post_categoria_inactiva_devuelve_409(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """RF-04: services are only published in an active category (Roadmap 3.10)."""
    usuario = _crear_profesional_con_perfil(db_session)
    categoria = crear_categoria(db_session, activa=False)

    _como_profesional(client_as, usuario)
    response = client_with_db.post(
        "/servicios", json=_payload(categoria_id=categoria.id)
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "La categoría no está activa"}


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"titulo": "", "descripcion": "Desc", "categoria_id": 1},
        {"titulo": "   ", "descripcion": "Desc", "categoria_id": 1},
        {"titulo": "Título", "descripcion": "  ", "categoria_id": 1},
        {"titulo": "Título", "descripcion": "Desc", "categoria_id": 0},
        {"titulo": "Título", "descripcion": "Desc", "categoria_id": None},
        {
            "titulo": "Título",
            "descripcion": "Desc",
            "categoria_id": 1,
            "condiciones": "   ",
        },
        {"titulo": "Título", "descripcion": "Desc", "categoria_id": 1, "perfil_id": 7},
        {"titulo": "Título", "descripcion": "Desc", "categoria_id": 1, "activo": False},
    ],
)
def test_post_payload_invalido_devuelve_422(
    client: TestClient,
    client_as: Callable[..., TestClient],
    payload: dict[str, object],
) -> None:
    """Blank values, nulls, zero ids and extra fields are rejected by schema."""
    client_as("profesional")
    response = client.post("/servicios", json=payload)
    assert response.status_code == 422


def test_post_usuario_inactivo_devuelve_401(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """require_role rejects deactivated accounts with 401 before the role check."""
    usuario = crear_usuario(db_session, rol="profesional", activo=False)
    categoria = crear_categoria(db_session)

    _como_profesional(client_as, usuario)
    response = client_with_db.post(
        "/servicios", json=_payload(categoria_id=categoria.id)
    )
    assert response.status_code == 401


# ---------------------------------------------------------------------------
# PATCH /servicios/{id} — edit own service
# ---------------------------------------------------------------------------


def test_patch_sin_token_devuelve_401(client: TestClient) -> None:
    """PATCH also fails closed without credentials."""
    response = client.patch("/servicios/1", json={"titulo": "Sin token"})
    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


@pytest.mark.parametrize("rol", ["cliente", "administrador"])
def test_patch_rol_no_profesional_devuelve_403(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    rol: str,
) -> None:
    """RF-04: only the owning professional edits a service; other roles get 403."""
    client_as(rol)
    response = client_with_db.patch("/servicios/1", json={"titulo": "Ajeno"})
    assert response.status_code == 403
    assert response.json() == {"detail": "No tenés permisos para esta acción"}


def test_patch_edita_servicio_propio(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """The owning professional edits its own service (200 + persisted row)."""
    servicio = _servicio_de_otro_profesional(db_session)

    _como_profesional(client_as, servicio.perfil.usuario)
    response = client_with_db.patch(
        f"/servicios/{servicio.id}",
        json={"titulo": "Instalación eléctrica", "condiciones": "Incluye materiales"},
    )

    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == RESPONSE_KEYS
    assert body["id"] == servicio.id
    assert body["titulo"] == "Instalación eléctrica"
    assert body["condiciones"] == "Incluye materiales"
    assert body["descripcion"] == servicio.descripcion
    assert body["activo"] is True

    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.titulo == "Instalación eléctrica"
    assert persistido.condiciones == "Incluye materiales"


def test_patch_condiciones_omitido_conserva_valor(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Omitting condiciones keeps the nullable column unchanged."""
    servicio = _servicio_de_otro_profesional(db_session)
    servicio.condiciones = "Condiciones originales"
    db_session.flush()

    _como_profesional(client_as, servicio.perfil.usuario)
    response = client_with_db.patch(
        f"/servicios/{servicio.id}", json={"titulo": "Título actualizado"}
    )

    assert response.status_code == 200
    assert response.json()["condiciones"] == "Condiciones originales"


def test_patch_condiciones_null_elimina_valor(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """An explicit null clears condiciones."""
    servicio = _servicio_de_otro_profesional(db_session)
    servicio.condiciones = "Condiciones originales"
    db_session.flush()

    _como_profesional(client_as, servicio.perfil.usuario)
    response = client_with_db.patch(
        f"/servicios/{servicio.id}", json={"condiciones": None}
    )

    assert response.status_code == 200
    assert response.json()["condiciones"] is None
    db_session.expire_all()
    assert db_session.get(Servicio, servicio.id).condiciones is None


def test_patch_condiciones_valido_actualiza_valor(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """A non-blank condiciones string replaces the previous value."""
    servicio = _servicio_de_otro_profesional(db_session)

    _como_profesional(client_as, servicio.perfil.usuario)
    response = client_with_db.patch(
        f"/servicios/{servicio.id}", json={"condiciones": "  Nueva condición  "}
    )

    assert response.status_code == 200
    assert response.json()["condiciones"] == "Nueva condición"


def test_patch_servicio_ajeno_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """A foreign service answers 404 (ocultamiento, contrato de seguridad §7)."""
    servicio = _servicio_de_otro_profesional(db_session)
    otro = _crear_profesional_con_perfil(db_session)

    _como_profesional(client_as, otro)
    response = client_with_db.patch(
        f"/servicios/{servicio.id}", json={"titulo": "Intento ajeno"}
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Servicio no encontrado"}
    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.titulo == servicio.titulo


def test_patch_servicio_inexistente_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """A missing service answers 404 with the same body as a foreign one."""
    usuario = _crear_profesional_con_perfil(db_session)

    _como_profesional(client_as, usuario)
    response = client_with_db.patch("/servicios/999999", json={"titulo": "Nadie"})

    assert response.status_code == 404
    assert response.json() == {"detail": "Servicio no encontrado"}


def test_patch_cambia_a_categoria_activa(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Moving a service to another active category succeeds (200)."""
    servicio = _servicio_de_otro_profesional(db_session)
    otra = crear_categoria(db_session)

    _como_profesional(client_as, servicio.perfil.usuario)
    response = client_with_db.patch(
        f"/servicios/{servicio.id}", json={"categoria_id": otra.id}
    )

    assert response.status_code == 200
    assert response.json()["categoria_id"] == otra.id
    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.categoria_id == otra.id


def test_patch_cambia_a_categoria_inactiva_devuelve_409(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Reassigning to an inactive category answers 409 without persisting."""
    servicio = _servicio_de_otro_profesional(db_session)
    inactiva = crear_categoria(db_session, activa=False)

    _como_profesional(client_as, servicio.perfil.usuario)
    response = client_with_db.patch(
        f"/servicios/{servicio.id}", json={"categoria_id": inactiva.id}
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "La categoría no está activa"}
    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.categoria_id == servicio.categoria_id


def test_patch_cambia_a_categoria_inexistente_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Reassigning to a missing category answers 404 without persisting."""
    servicio = _servicio_de_otro_profesional(db_session)

    _como_profesional(client_as, servicio.perfil.usuario)
    response = client_with_db.patch(
        f"/servicios/{servicio.id}", json={"categoria_id": 999999}
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Categoría no encontrada"}
    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.categoria_id == servicio.categoria_id


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"titulo": None},
        {"titulo": ""},
        {"descripcion": "  "},
        {"categoria_id": None},
        {"condiciones": "   "},
        {"activo": True},
        {"perfil_id": 7},
    ],
)
def test_patch_payload_invalido_devuelve_422(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    payload: dict[str, object],
) -> None:
    """Empty bodies, explicit nulls, blank texts and extra fields are rejected."""
    servicio = _servicio_de_otro_profesional(db_session)

    _como_profesional(client_as, servicio.perfil.usuario)
    response = client_with_db.patch(f"/servicios/{servicio.id}", json=payload)
    assert response.status_code == 422


def test_patch_usuario_inactivo_devuelve_401(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """require_role rejects deactivated accounts with 401 before the role check."""
    servicio = _servicio_de_otro_profesional(db_session, activo=False)

    _como_profesional(client_as, servicio.perfil.usuario)
    response = client_with_db.patch(
        f"/servicios/{servicio.id}", json={"titulo": "Inactivo"}
    )
    assert response.status_code == 401


# ---------------------------------------------------------------------------
# PATCH /servicios/{id}/desactivar — deactivate (task 4.4)
# ---------------------------------------------------------------------------


def test_desactivar_sin_token_devuelve_401(client: TestClient) -> None:
    """Deactivation also fails closed without credentials."""
    response = client.patch("/servicios/1/desactivar")
    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


def test_desactivar_rol_cliente_devuelve_403(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
) -> None:
    """RF-04 / SRS 2.1: clients never deactivate services."""
    client_as("cliente")
    response = client_with_db.patch("/servicios/1/desactivar")
    assert response.status_code == 403
    assert response.json() == {"detail": "No tenés permisos para esta acción"}


def test_desactivar_como_profesional_desactiva_el_suyo(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """The owning professional deactivates its own service (200 + persisted row)."""
    servicio = _servicio_de_otro_profesional(db_session)

    _como_profesional(client_as, servicio.perfil.usuario)
    response = client_with_db.patch(f"/servicios/{servicio.id}/desactivar")

    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == RESPONSE_KEYS
    assert body["id"] == servicio.id
    assert body["activo"] is False

    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.activo is False


def test_desactivar_como_profesional_ajeno_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """A foreign service answers 404 (ocultamiento, contrato de seguridad §7)."""
    servicio = _servicio_de_otro_profesional(db_session)
    otro = _crear_profesional_con_perfil(db_session)

    _como_profesional(client_as, otro)
    response = client_with_db.patch(f"/servicios/{servicio.id}/desactivar")

    assert response.status_code == 404
    assert response.json() == {"detail": "Servicio no encontrado"}
    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.activo is True


def test_desactivar_como_profesional_inexistente_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """A missing service answers 404 with the same body as a foreign one."""
    usuario = _crear_profesional_con_perfil(db_session)

    _como_profesional(client_as, usuario)
    response = client_with_db.patch("/servicios/999999/desactivar")

    assert response.status_code == 404
    assert response.json() == {"detail": "Servicio no encontrado"}


def test_desactivar_como_admin_desactiva_servicio_ajeno(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """RF-04 / SRS 2.1: the administrator deactivates any service."""
    servicio = _servicio_de_otro_profesional(db_session)

    client_as("administrador")
    response = client_with_db.patch(f"/servicios/{servicio.id}/desactivar")

    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == RESPONSE_KEYS
    assert body["id"] == servicio.id
    assert body["activo"] is False

    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.activo is False


def test_desactivar_como_admin_servicio_inexistente_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
) -> None:
    """The administrator gets 404 for a service that does not exist."""
    client_as("administrador")
    response = client_with_db.patch("/servicios/999999/desactivar")

    assert response.status_code == 404
    assert response.json() == {"detail": "Servicio no encontrado"}


def test_desactivar_dos_veces_responde_200(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Deactivation is idempotent: a second call answers 200 again."""
    servicio = _servicio_de_otro_profesional(db_session)

    _como_profesional(client_as, servicio.perfil.usuario)
    primera = client_with_db.patch(f"/servicios/{servicio.id}/desactivar")
    segunda = client_with_db.patch(f"/servicios/{servicio.id}/desactivar")

    assert primera.status_code == 200
    assert segunda.status_code == 200
    assert segunda.json()["activo"] is False
    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.activo is False


def test_desactivar_usuario_inactivo_devuelve_401(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """require_role rejects deactivated accounts with 401 before the role check."""
    servicio = _servicio_de_otro_profesional(db_session, activo=False)

    _como_profesional(client_as, servicio.perfil.usuario)
    response = client_with_db.patch(f"/servicios/{servicio.id}/desactivar")
    assert response.status_code == 401
