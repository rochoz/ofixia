"""Matriz de permisos endpoint x rol y sus pruebas (tarea 5.4).

Recorre todos los endpoints protegidos de la API y verifica:
- Sin token responde 401 con WWW-Authenticate: Bearer.
- Un rol no permitido responde 403.
- El rol permitido obtiene la respuesta de exito y se comprueban campos.
- Un recurso inexistente o de otro usuario responde 404.

La matriz completa esta en docs/matriz-permisos.md.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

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
    crear_solicitud,
    crear_usuario,
    crear_valoracion,
    uniq,
)

ROLES = ("cliente", "profesional", "administrador")
DETALLE_SIN_PERMISO = "No tenés permisos para esta acción"
DETALLE_SOLICITUD_NO_ENCONTRADA = "Solicitud no encontrada"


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
        "post-perfiles",
        "post",
        "/perfiles",
        frozenset({"profesional"}),
        {"nombre": "Perfil matriz"},
    ),
    Endpoint(
        "get-perfil-valoraciones",
        "get",
        "/perfiles/1/valoraciones",
        frozenset(ROLES),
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
        "patch-desactivar-servicio",
        "patch",
        "/servicios/1/desactivar",
        frozenset({"profesional", "administrador"}),
    ),
    Endpoint("get-servicios", "get", "/servicios", frozenset(ROLES)),
    Endpoint(
        "post-solicitudes",
        "post",
        "/solicitudes",
        frozenset({"cliente"}),
        {"servicio_id": 1, "mensaje": "Mensaje matriz"},
    ),
    Endpoint(
        "get-solicitudes",
        "get",
        "/solicitudes",
        frozenset({"cliente", "profesional"}),
    ),
    Endpoint(
        "get-solicitud",
        "get",
        "/solicitudes/1",
        frozenset({"cliente", "profesional"}),
    ),
    Endpoint(
        "patch-solicitud-presupuesto",
        "patch",
        "/solicitudes/1/presupuesto",
        frozenset({"profesional"}),
        {"monto_presupuesto": "100.00"},
    ),
    Endpoint(
        "patch-solicitud-aceptar",
        "patch",
        "/solicitudes/1/aceptar",
        frozenset({"cliente"}),
    ),
    Endpoint(
        "patch-solicitud-rechazar",
        "patch",
        "/solicitudes/1/rechazar",
        frozenset({"cliente"}),
    ),
    Endpoint(
        "patch-solicitud-finalizar",
        "patch",
        "/solicitudes/1/finalizar",
        frozenset({"profesional"}),
    ),
    Endpoint(
        "post-valoracion",
        "post",
        "/solicitudes/1/valoracion",
        frozenset({"cliente"}),
        {"puntaje": 5},
    ),
    Endpoint(
        "patch-usuarios-desactivar",
        "patch",
        "/usuarios/1/desactivar",
        frozenset({"administrador"}),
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
    expected: dict[str, object] | None = None
    expected_item: dict[str, object] | None = None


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
    response = _request(
        client_with_db,
        endpoint.method,
        endpoint.path,
        endpoint.body,
    )

    assert response.status_code == 403
    assert response.json() == {"detail": DETALLE_SIN_PERMISO}


def _caso_exito(endpoint_id: str, rol: str, db: Session) -> Caso:
    """Prepara los datos minimos para que el rol permitido tenga exito."""
    if endpoint_id == "get-categorias":
        categoria = crear_categoria(db)
        return Caso(
            rol,
            crear_usuario(db, rol=rol),
            "get",
            "/categorias",
            None,
            200,
            expected_item={
                "id": categoria.id,
                "nombre": categoria.nombre,
                "activa": True,
            },
        )
    if endpoint_id == "post-categorias":
        nombre = uniq("categoria")
        return Caso(
            "administrador",
            crear_usuario(db, rol="administrador"),
            "post",
            "/categorias",
            {"nombre": nombre},
            201,
            expected={"nombre": nombre, "activa": True},
        )
    if endpoint_id == "patch-categorias":
        categoria = crear_categoria(db)
        nombre = uniq("categoria")
        return Caso(
            "administrador",
            crear_usuario(db, rol="administrador"),
            "patch",
            f"/categorias/{categoria.id}",
            {"nombre": nombre},
            200,
            expected={"id": categoria.id, "nombre": nombre, "activa": True},
        )
    if endpoint_id == "post-perfiles":
        return Caso(
            "profesional",
            crear_usuario(db, rol="profesional"),
            "post",
            "/perfiles",
            {"nombre": "Perfil matriz", "localidad": "Posadas"},
            201,
            expected={
                "nombre": "Perfil matriz",
                "localidad": "Posadas",
                "presentacion": None,
                "telefono": None,
            },
        )
    if endpoint_id == "get-perfil-valoraciones":
        usuario = crear_usuario(db, rol=rol)
        perfil = crear_perfil(db, usuario=usuario)
        solicitud = crear_solicitud(
            db,
            servicio=crear_servicio(db, perfil=perfil),
            estado="finalizada",
        )
        crear_valoracion(
            db, solicitud=solicitud, puntaje=5, comentario="Excelente trabajo"
        )
        return Caso(
            rol,
            usuario,
            "get",
            f"/perfiles/{perfil.id}/valoraciones",
            None,
            200,
            expected_item={"puntaje": 5, "comentario": "Excelente trabajo"},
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
            expected={
                "categoria_id": categoria.id,
                "titulo": "Titulo matriz",
                "descripcion": "Descripcion matriz",
                "condiciones": None,
                "activo": True,
            },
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
            expected={"id": servicio.id, "titulo": "Titulo matriz editado"},
        )
    if endpoint_id == "patch-desactivar-servicio":
        servicio = crear_servicio(db)
        usuario = (
            servicio.perfil.usuario
            if rol == "profesional"
            else crear_usuario(db, rol="administrador")
        )
        return Caso(
            rol,
            usuario,
            "patch",
            f"/servicios/{servicio.id}/desactivar",
            None,
            200,
            expected={"id": servicio.id, "activo": False},
        )
    if endpoint_id == "get-servicios":
        servicio = crear_servicio(db)
        return Caso(
            rol,
            crear_usuario(db, rol=rol),
            "get",
            "/servicios",
            None,
            200,
            expected_item={"id": servicio.id, "activo": True},
        )
    if endpoint_id == "post-solicitudes":
        servicio = crear_servicio(db)
        usuario = crear_usuario(db, rol="cliente")
        return Caso(
            "cliente",
            usuario,
            "post",
            "/solicitudes",
            {"servicio_id": servicio.id, "mensaje": "Mensaje matriz"},
            201,
            expected={
                "cliente_id": usuario.id,
                "servicio_id": servicio.id,
                "mensaje": "Mensaje matriz",
                "monto_presupuesto": None,
                "fecha_reunion": None,
                "estado": "pendiente",
            },
        )
    if endpoint_id == "get-solicitudes":
        if rol == "cliente":
            servicio = crear_servicio(db)
            usuario = crear_usuario(db, rol="cliente")
            solicitud = crear_solicitud(db, cliente=usuario, servicio=servicio)
        else:
            usuario = crear_usuario(db, rol="profesional")
            perfil = crear_perfil(db, usuario=usuario)
            servicio = crear_servicio(db, perfil=perfil)
            solicitud = crear_solicitud(db, servicio=servicio)
        return Caso(
            rol,
            usuario,
            "get",
            "/solicitudes",
            None,
            200,
            expected_item={"id": solicitud.id, "estado": "pendiente"},
        )
    if endpoint_id == "get-solicitud":
        if rol == "cliente":
            servicio = crear_servicio(db)
            usuario = crear_usuario(db, rol="cliente")
            solicitud = crear_solicitud(db, cliente=usuario, servicio=servicio)
        else:
            usuario = crear_usuario(db, rol="profesional")
            perfil = crear_perfil(db, usuario=usuario)
            servicio = crear_servicio(db, perfil=perfil)
            solicitud = crear_solicitud(db, servicio=servicio)
        return Caso(
            rol,
            usuario,
            "get",
            f"/solicitudes/{solicitud.id}",
            None,
            200,
            expected={
                "id": solicitud.id,
                "mensaje": solicitud.mensaje,
                "estado": "pendiente",
            },
        )
    if endpoint_id == "patch-solicitud-presupuesto":
        usuario = crear_usuario(db, rol="profesional")
        perfil = crear_perfil(db, usuario=usuario)
        servicio = crear_servicio(db, perfil=perfil)
        solicitud = crear_solicitud(db, servicio=servicio)
        return Caso(
            "profesional",
            usuario,
            "patch",
            f"/solicitudes/{solicitud.id}/presupuesto",
            {"monto_presupuesto": "15000.00"},
            200,
            expected={"id": solicitud.id, "estado": "presupuestada"},
        )
    if endpoint_id == "patch-solicitud-aceptar":
        usuario = crear_usuario(db, rol="cliente")
        servicio = crear_servicio(db)
        solicitud = crear_solicitud(
            db,
            cliente=usuario,
            servicio=servicio,
            estado="presupuestada",
            monto_presupuesto=Decimal("15000.00"),
        )
        return Caso(
            "cliente",
            usuario,
            "patch",
            f"/solicitudes/{solicitud.id}/aceptar",
            None,
            200,
            expected={
                "id": solicitud.id,
                "cliente_id": usuario.id,
                "servicio_id": servicio.id,
                "estado": "aceptada",
            },
        )
    if endpoint_id == "patch-solicitud-rechazar":
        usuario = crear_usuario(db, rol="cliente")
        servicio = crear_servicio(db)
        solicitud = crear_solicitud(
            db,
            cliente=usuario,
            servicio=servicio,
            estado="presupuestada",
            monto_presupuesto=Decimal("15000.00"),
        )
        return Caso(
            "cliente",
            usuario,
            "patch",
            f"/solicitudes/{solicitud.id}/rechazar",
            None,
            200,
            expected={
                "id": solicitud.id,
                "cliente_id": usuario.id,
                "servicio_id": servicio.id,
                "estado": "rechazada",
            },
        )
    if endpoint_id == "patch-solicitud-finalizar":
        usuario = crear_usuario(db, rol="profesional")
        perfil = crear_perfil(db, usuario=usuario)
        servicio = crear_servicio(db, perfil=perfil)
        cliente = crear_usuario(db, rol="cliente")
        solicitud = crear_solicitud(
            db,
            cliente=cliente,
            servicio=servicio,
            estado="aceptada",
            monto_presupuesto=Decimal("15000.00"),
        )
        return Caso(
            "profesional",
            usuario,
            "patch",
            f"/solicitudes/{solicitud.id}/finalizar",
            None,
            200,
            expected={
                "id": solicitud.id,
                "cliente_id": cliente.id,
                "servicio_id": servicio.id,
                "estado": "finalizada",
            },
        )
    if endpoint_id == "post-valoracion":
        usuario = crear_usuario(db, rol="cliente")
        solicitud = crear_solicitud(db, cliente=usuario, estado="finalizada")
        return Caso(
            "cliente",
            usuario,
            "post",
            f"/solicitudes/{solicitud.id}/valoracion",
            {"puntaje": 5, "comentario": "Buen trabajo"},
            201,
            expected={
                "solicitud_id": solicitud.id,
                "puntaje": 5,
                "comentario": "Buen trabajo",
            },
        )
    if endpoint_id == "patch-usuarios-desactivar":
        admin = crear_usuario(db, rol="administrador")
        objetivo = crear_usuario(db, rol="cliente")
        return Caso(
            "administrador",
            admin,
            "patch",
            f"/usuarios/{objetivo.id}/desactivar",
            None,
            200,
            expected={
                "id": objetivo.id,
                "email": objetivo.email,
                "rol": "cliente",
                "activo": False,
            },
        )
    raise AssertionError(f"Endpoint sin caso de exito: {endpoint_id}")


EXITO_CASES = [
    pytest.param("get-categorias", "cliente", id="get-categorias-cliente"),
    pytest.param("get-categorias", "profesional", id="get-categorias-profesional"),
    pytest.param("get-categorias", "administrador", id="get-categorias-administrador"),
    pytest.param(
        "post-categorias", "administrador", id="post-categorias-administrador"
    ),
    pytest.param(
        "patch-categorias", "administrador", id="patch-categorias-administrador"
    ),
    pytest.param("post-perfiles", "profesional", id="post-perfiles-profesional"),
    pytest.param(
        "get-perfil-valoraciones", "cliente", id="get-perfil-valoraciones-cliente"
    ),
    pytest.param(
        "get-perfil-valoraciones",
        "profesional",
        id="get-perfil-valoraciones-profesional",
    ),
    pytest.param(
        "get-perfil-valoraciones",
        "administrador",
        id="get-perfil-valoraciones-administrador",
    ),
    pytest.param("post-servicios", "profesional", id="post-servicios-profesional"),
    pytest.param("patch-servicios", "profesional", id="patch-servicios-profesional"),
    pytest.param("post-solicitudes", "cliente", id="post-solicitudes-cliente"),
    pytest.param("get-solicitudes", "cliente", id="get-solicitudes-cliente"),
    pytest.param("get-solicitudes", "profesional", id="get-solicitudes-profesional"),
    pytest.param("get-solicitud", "cliente", id="get-solicitud-cliente"),
    pytest.param("get-solicitud", "profesional", id="get-solicitud-profesional"),
    pytest.param(
        "patch-solicitud-presupuesto",
        "profesional",
        id="patch-solicitud-presupuesto-profesional",
    ),
    pytest.param(
        "patch-solicitud-aceptar",
        "cliente",
        id="patch-solicitud-aceptar-cliente",
    ),
    pytest.param(
        "patch-solicitud-rechazar",
        "cliente",
        id="patch-solicitud-rechazar-cliente",
    ),
    pytest.param(
        "patch-solicitud-finalizar",
        "profesional",
        id="patch-solicitud-finalizar-profesional",
    ),
    pytest.param(
        "patch-desactivar-servicio",
        "profesional",
        id="patch-desactivar-servicio-profesional",
    ),
    pytest.param(
        "patch-desactivar-servicio",
        "administrador",
        id="patch-desactivar-servicio-administrador",
    ),
    pytest.param("get-servicios", "cliente", id="get-servicios-cliente"),
    pytest.param("get-servicios", "profesional", id="get-servicios-profesional"),
    pytest.param("get-servicios", "administrador", id="get-servicios-administrador"),
    pytest.param("post-valoracion", "cliente", id="post-valoracion-cliente"),
    pytest.param(
        "patch-usuarios-desactivar",
        "administrador",
        id="patch-usuarios-desactivar-administrador",
    ),
]


@pytest.mark.parametrize(("endpoint_id", "rol"), EXITO_CASES)
def test_rol_permitido_accede(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    endpoint_id: str,
    rol: str,
) -> None:
    """El rol permitido obtiene la respuesta de exito del endpoint."""
    caso = _caso_exito(endpoint_id, rol, db_session)
    _simular(client_as, caso.rol, caso.usuario)

    response = _request(client_with_db, caso.method, caso.path, caso.body)

    assert response.status_code == caso.status
    body = response.json()
    if caso.status == 201:
        assert isinstance(body["id"], int)
    if caso.expected is not None:
        for campo, valor in caso.expected.items():
            assert body[campo] == valor
    if caso.expected_item is not None:
        assert any(
            all(item.get(campo) == valor for campo, valor in caso.expected_item.items())
            for item in body
        )
    if endpoint_id == "patch-solicitud-presupuesto":
        assert Decimal(body["monto_presupuesto"]) == Decimal("15000.00")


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
    if case_id == "solicitud-inexistente":
        return Caso(
            "cliente",
            crear_usuario(db, rol="cliente"),
            "get",
            "/solicitudes/999999",
            None,
            404,
            DETALLE_SOLICITUD_NO_ENCONTRADA,
        )
    if case_id == "solicitud-ajena-cliente":
        servicio = crear_servicio(db)
        cliente = crear_usuario(db, rol="cliente")
        solicitud = crear_solicitud(db, cliente=cliente, servicio=servicio)
        otro_cliente = crear_usuario(db, rol="cliente")
        return Caso(
            "cliente",
            otro_cliente,
            "get",
            f"/solicitudes/{solicitud.id}",
            None,
            404,
            DETALLE_SOLICITUD_NO_ENCONTRADA,
        )
    if case_id == "solicitud-ajena-profesional":
        perfil = crear_perfil(db)
        servicio = crear_servicio(db, perfil=perfil)
        solicitud = crear_solicitud(db, servicio=servicio)
        otro_profesional = crear_usuario(db, rol="profesional")
        crear_perfil(db, usuario=otro_profesional)
        return Caso(
            "profesional",
            otro_profesional,
            "get",
            f"/solicitudes/{solicitud.id}",
            None,
            404,
            DETALLE_SOLICITUD_NO_ENCONTRADA,
        )
    if case_id == "presupuesto-solicitud-inexistente":
        return Caso(
            "profesional",
            crear_usuario(db, rol="profesional"),
            "patch",
            "/solicitudes/999999/presupuesto",
            {"monto_presupuesto": "100.00"},
            404,
            DETALLE_SOLICITUD_NO_ENCONTRADA,
        )
    if case_id == "presupuesto-solicitud-ajena":
        perfil = crear_perfil(db)
        servicio = crear_servicio(db, perfil=perfil)
        solicitud = crear_solicitud(db, servicio=servicio)
        otro_profesional = crear_usuario(db, rol="profesional")
        crear_perfil(db, usuario=otro_profesional)
        return Caso(
            "profesional",
            otro_profesional,
            "patch",
            f"/solicitudes/{solicitud.id}/presupuesto",
            {"monto_presupuesto": "100.00"},
            404,
            DETALLE_SOLICITUD_NO_ENCONTRADA,
        )
    if case_id == "perfil-valoraciones-inexistente":
        return Caso(
            "cliente",
            crear_usuario(db, rol="cliente"),
            "get",
            "/perfiles/999999/valoraciones",
            None,
            404,
            "Perfil no encontrado",
        )
    if case_id == "aceptar-solicitud-inexistente":
        return Caso(
            "cliente",
            crear_usuario(db, rol="cliente"),
            "patch",
            "/solicitudes/999999/aceptar",
            None,
            404,
            DETALLE_SOLICITUD_NO_ENCONTRADA,
        )
    if case_id == "aceptar-solicitud-ajena":
        cliente = crear_usuario(db, rol="cliente")
        servicio = crear_servicio(db)
        solicitud = crear_solicitud(
            db,
            cliente=cliente,
            servicio=servicio,
            estado="presupuestada",
            monto_presupuesto=Decimal("100.00"),
        )
        otro_cliente = crear_usuario(db, rol="cliente")
        return Caso(
            "cliente",
            otro_cliente,
            "patch",
            f"/solicitudes/{solicitud.id}/aceptar",
            None,
            404,
            DETALLE_SOLICITUD_NO_ENCONTRADA,
        )
    if case_id == "rechazar-solicitud-inexistente":
        return Caso(
            "cliente",
            crear_usuario(db, rol="cliente"),
            "patch",
            "/solicitudes/999999/rechazar",
            None,
            404,
            DETALLE_SOLICITUD_NO_ENCONTRADA,
        )
    if case_id == "rechazar-solicitud-ajena":
        cliente = crear_usuario(db, rol="cliente")
        servicio = crear_servicio(db)
        solicitud = crear_solicitud(
            db,
            cliente=cliente,
            servicio=servicio,
            estado="presupuestada",
            monto_presupuesto=Decimal("100.00"),
        )
        otro_cliente = crear_usuario(db, rol="cliente")
        return Caso(
            "cliente",
            otro_cliente,
            "patch",
            f"/solicitudes/{solicitud.id}/rechazar",
            None,
            404,
            DETALLE_SOLICITUD_NO_ENCONTRADA,
        )
    if case_id == "finalizar-solicitud-inexistente":
        return Caso(
            "profesional",
            crear_usuario(db, rol="profesional"),
            "patch",
            "/solicitudes/999999/finalizar",
            None,
            404,
            DETALLE_SOLICITUD_NO_ENCONTRADA,
        )
    if case_id == "finalizar-solicitud-ajena":
        perfil = crear_perfil(db)
        servicio = crear_servicio(db, perfil=perfil)
        solicitud = crear_solicitud(
            db,
            servicio=servicio,
            estado="aceptada",
            monto_presupuesto=Decimal("100.00"),
        )
        otro_profesional = crear_usuario(db, rol="profesional")
        crear_perfil(db, usuario=otro_profesional)
        return Caso(
            "profesional",
            otro_profesional,
            "patch",
            f"/solicitudes/{solicitud.id}/finalizar",
            None,
            404,
            DETALLE_SOLICITUD_NO_ENCONTRADA,
        )
    if case_id == "usuario-inexistente":
        return Caso(
            "administrador",
            crear_usuario(db, rol="administrador"),
            "patch",
            "/usuarios/999999/desactivar",
            None,
            404,
            "Usuario no encontrado",
        )
    raise AssertionError(f"Caso 404 desconocido: {case_id}")


CASOS_404 = (
    "categoria-inexistente",
    "servicio-categoria-inexistente",
    "servicio-inexistente",
    "servicio-ajeno",
    "solicitud-servicio-inexistente",
    "solicitud-servicio-inactivo",
    "solicitud-inexistente",
    "solicitud-ajena-cliente",
    "solicitud-ajena-profesional",
    "presupuesto-solicitud-inexistente",
    "presupuesto-solicitud-ajena",
    "perfil-valoraciones-inexistente",
    "aceptar-solicitud-inexistente",
    "aceptar-solicitud-ajena",
    "rechazar-solicitud-inexistente",
    "rechazar-solicitud-ajena",
    "finalizar-solicitud-inexistente",
    "finalizar-solicitud-ajena",
    "usuario-inexistente",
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
