"""Matriz de permisos endpoint x rol y sus pruebas (tarea 5.4).

Recorre todos los endpoints protegidos de la API y verifica:
- Sin token responde 401 con WWW-Authenticate: Bearer.
- Un rol no permitido responde 403.
- El rol permitido obtiene la respuesta de exito.
- Un recurso inexistente o de otro usuario responde 404.

La matriz completa esta en docs/matriz-permisos.md.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy.orm import Session

from app.models import Usuario
from tests.conftest import SimulatedUser
from tests.models.conftest import (
    crear_categoria,
    crear_perfil,
    crear_servicio,
    crear_usuario,
    uniq,
)

ROLES = ("cliente", "profesional", "administrador")
DETALLE_SIN_PERMISO = "No tenés permisos para esta acción"


@dataclass(frozen=True)
class Endpoint:
    """Endpoint protegido y los roles que pueden usarlo."""

    id: str
    method: str
    path: str
    allowed_roles: frozenset[str]
    body: dict[str, object] | None = None


ENDPOINTS = (
    Endpoint("get-categorias", "get", "/categorias", frozenset(ROLES)),
    Endpoint(
        "post-categorias",
        "post",
        "/categorias",
        frozenset({"administrador"}),
        {"nombre": "Categoria matriz"},
    ),
    Endpoint(
        "patch-categorias",
        "patch",
        "/categorias/1",
        frozenset({"administrador"}),
        {"nombre": "Categoria matriz editada"},
    ),
    Endpoint(
        "post-servicios",
        "post",
        "/servicios",
        frozenset({"profesional"}),
        {
            "titulo": "Titulo matriz",
            "descripcion": "Descripcion matriz",
            "categoria_id": 1,
        },
    ),
    Endpoint(
        "patch-servicios",
        "patch",
        "/servicios/1",
        frozenset({"profesional"}),
        {"titulo": "Titulo matriz editado"},
    ),
    Endpoint(
        "post-solicitudes",
        "post",
        "/solicitudes",
        frozenset({"cliente"}),
        {"servicio_id": 1, "mensaje": "Mensaje matriz"},
    ),
)

DENIED_CASES = [
    pytest.param(endpoint, rol, id=f"{endpoint.id}-{rol}")
    for endpoint in ENDPOINTS
    for rol in ROLES
    if rol not in endpoint.allowed_roles
]


@dataclass(frozen=True)
class Caso:
    """Caso concreto: quien llama, que llama y que respuesta espera."""

    rol: str
    usuario: Usuario
    method: str
    path: str
    body: dict[str, object] | None
    status: int
    detail: str | None = None


def _request(
    client: TestClient,
    method: str,
    path: str,
    body: dict[str, object] | None = None,
) -> Response:
    """Ejecuta la peticion HTTP indicada por el metodo."""
    request = getattr(client, method)
    if body is None:
        return request(path)
    return request(path, json=body)


def _simular(
    client_as: Callable[..., TestClient],
    rol: str,
    usuario: Usuario,
) -> TestClient:
    """Simula la sesion del usuario con el rol indicado."""
    return client_as(
        rol,
        SimulatedUser(id=usuario.id, email=usuario.email, rol=rol),
    )


@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=lambda endpoint: endpoint.id)
def test_sin_token_responde_401(client: TestClient, endpoint: Endpoint) -> None:
    """Todo endpoint protegido responde 401 sin token."""
    response = _request(client, endpoint.method, endpoint.path, endpoint.body)

    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


@pytest.mark.parametrize(("endpoint", "rol"), DENIED_CASES)
def test_rol_no_permitido_responde_403(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    endpoint: Endpoint,
    rol: str,
) -> None:
    """Cada endpoint rechaza con 403 a los roles que no tienen permiso."""
    client_as(rol)
    response = _request(client_with_db, endpoint.method,
                        endpoint.path, endpoint.body)

    assert response.status_code == 403
    assert response.json() == {"detail": DETALLE_SIN_PERMISO}


def _caso_exito(endpoint_id: str, db: Session) -> Caso:
    """Prepara los datos minimos para que el rol permitido tenga exito."""
    if endpoint_id == "get-categorias":
        return Caso(
            "cliente",
            crear_usuario(db, rol="cliente"),
            "get",
            "/categorias",
            None,
            200,
        )
    if endpoint_id == "post-categorias":
        return Caso(
            "administrador",
            crear_usuario(db, rol="administrador"),
            "post",
            "/categorias",
            {"nombre": uniq("categoria")},
            201,
        )
    if endpoint_id == "patch-categorias":
        categoria = crear_categoria(db)
        return Caso(
            "administrador",
            crear_usuario(db, rol="administrador"),
            "patch",
            f"/categorias/{categoria.id}",
            {"nombre": uniq("categoria")},
            200,
        )
    if endpoint_id == "post-servicios":
        usuario = crear_usuario(db, rol="profesional")
        crear_perfil(db, usuario=usuario)
        categoria = crear_categoria(db)
        return Caso(
            "profesional",
            usuario,
            "post",
            "/servicios",
            {
                "titulo": "Titulo matriz",
                "descripcion": "Descripcion matriz",
                "categoria_id": categoria.id,
            },
            201,
        )
    if endpoint_id == "patch-servicios":
        usuario = crear_usuario(db, rol="profesional")
        perfil = crear_perfil(db, usuario=usuario)
        servicio = crear_servicio(db, perfil=perfil)
        return Caso(
            "profesional",
            usuario,
            "patch",
            f"/servicios/{servicio.id}",
            {"titulo": "Titulo matriz editado"},
            200,
        )
    if endpoint_id == "post-solicitudes":
        servicio = crear_servicio(db)
        return Caso(
            "cliente",
            crear_usuario(db, rol="cliente"),
            "post",
            "/solicitudes",
            {"servicio_id": servicio.id, "mensaje": "Mensaje matriz"},
            201,
        )
    raise AssertionError(f"Endpoint sin caso de exito: {endpoint_id}")


@pytest.mark.parametrize("endpoint_id", [endpoint.id for endpoint in ENDPOINTS])
def test_rol_permitido_accede(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    endpoint_id: str,
) -> None:
    """El rol permitido obtiene la respuesta de exito del endpoint."""
    caso = _caso_exito(endpoint_id, db_session)
    _simular(client_as, caso.rol, caso.usuario)

    response = _request(client_with_db, caso.method, caso.path, caso.body)

    assert response.status_code == caso.status


def _caso_404(case_id: str, db: Session) -> Caso:
    """Prepara un recurso inexistente o ajeno para esperar 404."""
    if case_id == "categoria-inexistente":
        return Caso(
            "administrador",
            crear_usuario(db, rol="administrador"),
            "patch",
            "/categorias/999999",
            {"nombre": uniq("categoria")},
            404,
            "Categoría no encontrada",
        )
    if case_id == "servicio-categoria-inexistente":
        usuario = crear_usuario(db, rol="profesional")
        crear_perfil(db, usuario=usuario)
        return Caso(
            "profesional",
            usuario,
            "post",
            "/servicios",
            {
                "titulo": "Titulo matriz",
                "descripcion": "Descripcion matriz",
                "categoria_id": 999999,
            },
            404,
            "Categoría no encontrada",
        )
    if case_id == "servicio-inexistente":
        usuario = crear_usuario(db, rol="profesional")
        crear_perfil(db, usuario=usuario)
        return Caso(
            "profesional",
            usuario,
            "patch",
            "/servicios/999999",
            {"titulo": "Titulo matriz editado"},
            404,
            "Servicio no encontrado",
        )
    if case_id == "servicio-ajeno":
        perfil_ajeno = crear_perfil(db)
        servicio_ajeno = crear_servicio(db, perfil=perfil_ajeno)
        usuario = crear_usuario(db, rol="profesional")
        crear_perfil(db, usuario=usuario)
        return Caso(
            "profesional",
            usuario,
            "patch",
            f"/servicios/{servicio_ajeno.id}",
            {"titulo": "Titulo matriz editado"},
            404,
            "Servicio no encontrado",
        )
    if case_id == "solicitud-servicio-inexistente":
        return Caso(
            "cliente",
            crear_usuario(db, rol="cliente"),
            "post",
            "/solicitudes",
            {"servicio_id": 999999, "mensaje": "Mensaje matriz"},
            404,
            "Servicio no encontrado",
        )
    if case_id == "solicitud-servicio-inactivo":
        servicio = crear_servicio(db, activo=False)
        return Caso(
            "cliente",
            crear_usuario(db, rol="cliente"),
            "post",
            "/solicitudes",
            {"servicio_id": servicio.id, "mensaje": "Mensaje matriz"},
            404,
            "Servicio no encontrado",
        )
    raise AssertionError(f"Caso 404 desconocido: {case_id}")


CASOS_404 = (
    "categoria-inexistente",
    "servicio-categoria-inexistente",
    "servicio-inexistente",
    "servicio-ajeno",
    "solicitud-servicio-inexistente",
    "solicitud-servicio-inactivo",
)


@pytest.mark.parametrize("case_id", CASOS_404)
def test_recurso_inexistente_o_ajeno_responde_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    case_id: str,
) -> None:
    """Un recurso inexistente o de otro usuario responde 404."""
    caso = _caso_404(case_id, db_session)
    _simular(client_as, caso.rol, caso.usuario)

    response = _request(client_with_db, caso.method, caso.path, caso.body)

    assert response.status_code == caso.status
    assert response.json() == {"detail": caso.detail}
