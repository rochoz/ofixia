"""HTTP tests for professional profile creation (task 3.12)."""

from __future__ import annotations

from collections.abc import Callable
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.main import app
from app.models import PerfilProfesional, Usuario
from app.services.perfiles import crear_perfil_profesional
from tests.conftest import SimulatedUser
from tests.models.conftest import crear_perfil, crear_usuario

_DUPLICATE_DETAIL = "Ya existe un perfil profesional para este usuario"


def _como_usuario(
    client_as: Callable[..., TestClient],
    usuario: Usuario,
) -> TestClient:
    return client_as(
        usuario.rol,
        SimulatedUser(
            id=usuario.id,
            email=usuario.email,
            rol=usuario.rol,
            activo=usuario.activo,
        ),
    )


def test_profesional_crea_perfil_vinculado_y_respuesta_publica(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    usuario = crear_usuario(db_session, rol="profesional")
    _como_usuario(client_as, usuario)

    response = client_with_db.post(
        "/perfiles",
        json={
            "nombre": "Ana",
            "presentacion": "Electricista",
            "localidad": "Posadas",
            "telefono": "123",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "nombre", "presentacion", "localidad", "telefono"}
    assert body["nombre"] == "Ana"
    perfil = db_session.get(PerfilProfesional, body["id"])
    assert perfil is not None
    assert perfil.usuario_id == usuario.id


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ({"nombre": "Ana"}, (None, None, None)),
        (
            {
                "nombre": "Ana",
                "presentacion": None,
                "localidad": None,
                "telefono": None,
            },
            (None, None, None),
        ),
    ],
)
def test_campos_opcionales_omitidos_o_null_se_persisten_como_null(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    payload: dict[str, object],
    expected: tuple[None, None, None],
) -> None:
    usuario = crear_usuario(db_session, rol="profesional")
    _como_usuario(client_as, usuario)

    response = client_with_db.post("/perfiles", json=payload)

    assert response.status_code == 201
    perfil = db_session.get(PerfilProfesional, response.json()["id"])
    assert perfil is not None
    assert (perfil.presentacion, perfil.localidad, perfil.telefono) == expected


def test_segundo_perfil_del_mismo_profesional_devuelve_409(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    usuario = crear_usuario(db_session, rol="profesional")
    crear_perfil(db_session, usuario=usuario)
    _como_usuario(client_as, usuario)

    response = client_with_db.post("/perfiles", json={"nombre": "Otro"})

    assert response.status_code == 409
    assert response.json() == {"detail": _DUPLICATE_DETAIL}


def test_dos_profesionales_crean_sus_perfiles_independientes(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    primero = crear_usuario(db_session, rol="profesional")
    segundo = crear_usuario(db_session, rol="profesional")
    _como_usuario(client_as, primero)
    primera_respuesta = client_with_db.post("/perfiles", json={"nombre": "Uno"})
    _como_usuario(client_as, segundo)
    segunda_respuesta = client_with_db.post("/perfiles", json={"nombre": "Dos"})

    assert primera_respuesta.status_code == 201
    assert segunda_respuesta.status_code == 201
    assert primera_respuesta.json()["id"] != segunda_respuesta.json()["id"]
    assert db_session.scalar(
        select(PerfilProfesional).where(
            PerfilProfesional.usuario_id == primero.id
        )
    )
    assert db_session.scalar(
        select(PerfilProfesional).where(
            PerfilProfesional.usuario_id == segundo.id
        )
    )


@pytest.mark.parametrize("rol", ["cliente", "administrador"])
def test_rol_no_profesional_devuelve_403(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    rol: str,
) -> None:
    usuario = crear_usuario(db_session, rol=rol)
    _como_usuario(client_as, usuario)

    response = client_with_db.post("/perfiles", json={"nombre": "No permitido"})

    assert response.status_code == 403


def test_sin_autenticacion_devuelve_401(client: TestClient) -> None:
    response = client.post("/perfiles", json={"nombre": "Ana"})
    assert response.status_code == 401


def test_usuario_inactivo_devuelve_401(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    usuario = crear_usuario(db_session, rol="profesional", activo=False)
    _como_usuario(client_as, usuario)

    response = client_with_db.post("/perfiles", json={"nombre": "Ana"})

    assert response.status_code == 401


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"nombre": None},
        {"nombre": 7},
        {"nombre": "Ana", "usuario_id": 999},
        {"nombre": "Ana", "id": 999},
    ],
)
def test_payload_invalido_o_campos_adicionales_devuelve_422(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    payload: dict[str, object],
) -> None:
    client_as("profesional")
    response = client_with_db.post("/perfiles", json=payload)
    assert response.status_code == 422


def test_error_unique_simulado_con_constraint_de_usuario_devuelve_409(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    usuario = crear_usuario(db_session, rol="profesional")
    _como_usuario(client_as, usuario)

    def fail_on_commit() -> None:
        diagnostic = SimpleNamespace(
            constraint_name="perfiles_profesionales_usuario_id_key"
        )
        raise IntegrityError(
            "INSERT", {}, SimpleNamespace(diag=diagnostic)
        )

    monkeypatch.setattr(db_session, "commit", fail_on_commit)
    response = client_with_db.post("/perfiles", json={"nombre": "Ana"})

    assert response.status_code == 409
    assert "SQLAlchemy" not in response.text
    assert db_session.execute(select(1)).scalar_one() == 1


def test_unique_real_de_postgres_devuelve_409_y_recupera_sesion(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The real PostgreSQL UNIQUE constraint maps to 409 and rolls back."""
    usuario = crear_usuario(db_session, rol="profesional")
    usuario_id = usuario.id
    perfil_existente = crear_perfil(db_session, usuario=usuario)
    perfil_id = perfil_existente.id
    db_session.commit()
    _como_usuario(client_as, usuario)

    scalar_original = db_session.scalar

    def omitir_una_vez_el_precheck(statement):
        monkeypatch.setattr(db_session, "scalar", scalar_original)
        return None

    # Bypass only the precheck so the insert reaches PostgreSQL's actual
    # UNIQUE constraint. This exercises constraint handling, not concurrency.
    monkeypatch.setattr(db_session, "scalar", omitir_una_vez_el_precheck)
    response = client_with_db.post("/perfiles", json={"nombre": "Duplicado"})

    assert response.status_code == 409
    assert response.json() == {"detail": _DUPLICATE_DETAIL}
    assert db_session.execute(select(1)).scalar_one() == 1
    perfil_persistido = db_session.get(PerfilProfesional, perfil_id)
    assert perfil_persistido is not None
    assert perfil_persistido.usuario_id == usuario_id


def test_otro_integrity_error_no_se_mapea_como_duplicado(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    usuario = crear_usuario(db_session, rol="profesional")
    _como_usuario(client_as, usuario)

    def fail_on_commit() -> None:
        raise IntegrityError(
            "INSERT",
            {},
            SimpleNamespace(
                diag=SimpleNamespace(constraint_name="otra_restriccion")
            ),
        )

    monkeypatch.setattr(db_session, "commit", fail_on_commit)
    response = TestClient(app, raise_server_exceptions=False).post(
        "/perfiles", json={"nombre": "Ana"}
    )

    assert response.status_code == 500
    assert _DUPLICATE_DETAIL not in response.text
    assert db_session.execute(select(1)).scalar_one() == 1


def test_error_persistencia_hace_rollback_y_no_expone_detalles(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    usuario = crear_usuario(db_session, rol="profesional")
    _como_usuario(client_as, usuario)

    def fail_on_commit() -> None:
        raise SQLAlchemyError("detalle interno confidencial")

    monkeypatch.setattr(db_session, "commit", fail_on_commit)
    response = TestClient(app, raise_server_exceptions=False).post(
        "/perfiles", json={"nombre": "Ana"}
    )

    assert response.status_code == 500
    assert "detalle interno confidencial" not in response.text
    assert db_session.execute(select(1)).scalar_one() == 1


def test_error_sqlalchemy_en_consulta_hace_rollback_y_sesion_reutilizable(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_on_query(statement) -> None:
        raise SQLAlchemyError("fallo de consulta")

    monkeypatch.setattr(db_session, "scalar", fail_on_query)

    with pytest.raises(SQLAlchemyError, match="fallo de consulta"):
        crear_perfil_profesional(
            db_session,
            usuario_id=123,
            nombre="Ana",
            presentacion=None,
            localidad=None,
            telefono=None,
        )

    assert db_session.execute(select(1)).scalar_one() == 1
