"""HTTP tests for professional profile creation and editing (tasks 3.12, 4.5)."""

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
_PROFILE_NOT_FOUND_DETAIL = "Perfil no encontrado"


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


# --- Edición de perfil (task 4.5) ---


def test_profesional_edita_su_perfil_y_recibe_respuesta_publica(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    usuario = crear_usuario(db_session, rol="profesional")
    perfil = crear_perfil(
        db_session,
        usuario=usuario,
        nombre="Ana",
        presentacion="Electricista",
        localidad="Posadas",
        telefono="123",
    )
    _como_usuario(client_as, usuario)

    response = client_with_db.patch(
        f"/perfiles/{perfil.id}",
        json={
            "nombre": "Ana Maria",
            "presentacion": "Electricista matriculada",
            "localidad": "Garupa",
            "telefono": "3364000000",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"id", "nombre", "presentacion", "localidad", "telefono"}
    assert body["id"] == perfil.id
    assert body["nombre"] == "Ana Maria"
    actualizado = db_session.get(PerfilProfesional, perfil.id)
    assert actualizado is not None
    assert actualizado.nombre == "Ana Maria"
    assert actualizado.localidad == "Garupa"
    assert actualizado.usuario_id == usuario.id


def test_edicion_parcial_conserva_los_campos_omitidos(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    usuario = crear_usuario(db_session, rol="profesional")
    perfil = crear_perfil(
        db_session,
        usuario=usuario,
        nombre="Ana",
        presentacion="Electricista",
        localidad="Posadas",
        telefono="123",
    )
    _como_usuario(client_as, usuario)

    response = client_with_db.patch(
        f"/perfiles/{perfil.id}", json={"nombre": "Ana Maria"}
    )

    assert response.status_code == 200
    actualizado = db_session.get(PerfilProfesional, perfil.id)
    assert actualizado is not None
    assert actualizado.nombre == "Ana Maria"
    assert (
        actualizado.presentacion,
        actualizado.localidad,
        actualizado.telefono,
    ) == ("Electricista", "Posadas", "123")


def test_null_explicito_limpia_los_campos_anulables(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    usuario = crear_usuario(db_session, rol="profesional")
    perfil = crear_perfil(
        db_session,
        usuario=usuario,
        nombre="Ana",
        presentacion="Electricista",
        localidad="Posadas",
        telefono="123",
    )
    _como_usuario(client_as, usuario)

    response = client_with_db.patch(
        f"/perfiles/{perfil.id}",
        json={"presentacion": None, "localidad": None, "telefono": None},
    )

    assert response.status_code == 200
    actualizado = db_session.get(PerfilProfesional, perfil.id)
    assert actualizado is not None
    assert (
        actualizado.presentacion,
        actualizado.localidad,
        actualizado.telefono,
    ) == (None, None, None)
    assert actualizado.nombre == "Ana"


def test_nombre_se_recorta_en_los_extremos(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    usuario = crear_usuario(db_session, rol="profesional")
    perfil = crear_perfil(db_session, usuario=usuario, nombre="Ana")
    _como_usuario(client_as, usuario)

    response = client_with_db.patch(
        f"/perfiles/{perfil.id}", json={"nombre": "  Ana Maria  "}
    )

    assert response.status_code == 200
    assert response.json()["nombre"] == "Ana Maria"


def test_editar_perfil_ajeno_devuelve_404_con_igual_detalle_que_inexistente(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    """Criterion of task 4.5: editing another professional's profile fails."""
    dueno = crear_usuario(db_session, rol="profesional")
    ajeno = crear_usuario(db_session, rol="profesional")
    perfil_ajeno = crear_perfil(db_session, usuario=ajeno, nombre="Ajeno")
    _como_usuario(client_as, dueno)

    ajena = client_with_db.patch(
        f"/perfiles/{perfil_ajeno.id}", json={"nombre": "Hackeado"}
    )
    inexistente = client_with_db.patch(
        "/perfiles/999999", json={"nombre": "Hackeado"}
    )

    assert ajena.status_code == 404
    assert inexistente.status_code == 404
    assert ajena.json() == {"detail": _PROFILE_NOT_FOUND_DETAIL}
    assert inexistente.json() == ajena.json()
    # The foreign profile must remain untouched.
    perfil_intacto = db_session.get(PerfilProfesional, perfil_ajeno.id)
    assert perfil_intacto is not None
    assert perfil_intacto.nombre == "Ajeno"


def test_profesional_sin_perfil_propio_devuelve_404(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    ajeno = crear_usuario(db_session, rol="profesional")
    perfil_ajeno = crear_perfil(db_session, usuario=ajeno)
    sin_perfil = crear_usuario(db_session, rol="profesional")
    _como_usuario(client_as, sin_perfil)

    response = client_with_db.patch(
        f"/perfiles/{perfil_ajeno.id}", json={"nombre": "Hackeado"}
    )

    assert response.status_code == 404
    assert response.json() == {"detail": _PROFILE_NOT_FOUND_DETAIL}


@pytest.mark.parametrize("rol", ["cliente", "administrador"])
def test_rol_no_profesional_editar_devuelve_403(
    rol: str,
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    usuario = crear_usuario(db_session, rol=rol)
    dueno = crear_usuario(db_session, rol="profesional")
    perfil = crear_perfil(db_session, usuario=dueno)
    _como_usuario(client_as, usuario)

    response = client_with_db.patch(
        f"/perfiles/{perfil.id}", json={"nombre": "No permitido"}
    )

    assert response.status_code == 403


def test_editar_sin_autenticacion_devuelve_401(client: TestClient) -> None:
    response = client.patch("/perfiles/1", json={"nombre": "Ana"})
    assert response.status_code == 401


def test_editar_usuario_inactivo_devuelve_401(
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
    db_session: Session,
) -> None:
    usuario = crear_usuario(db_session, rol="profesional", activo=False)
    _como_usuario(client_as, usuario)

    response = client_with_db.patch("/perfiles/1", json={"nombre": "Ana"})

    assert response.status_code == 401


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"nombre": None},
        {"nombre": ""},
        {"nombre": "   "},
        {"presentacion": "   "},
        {"localidad": ""},
        {"telefono": "  "},
        {"nombre": "Ana", "usuario_id": 999},
        {"nombre": "Ana", "id": 999},
        {"nombre": "Ana", "rol": "administrador"},
        {"nombre": "Ana", "activo": False},
    ],
)
def test_payload_invalido_o_campos_adicionales_editar_devuelve_422(
    payload: dict[str, object],
    client_with_db: TestClient,
    client_as: Callable[..., TestClient],
) -> None:
    client_as("profesional")
    response = client_with_db.patch("/perfiles/1", json=payload)
    assert response.status_code == 422
