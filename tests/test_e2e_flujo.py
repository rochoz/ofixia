"""Prueba E2E del flujo completo con tokens reales (tarea 5.2, Roadmap 5.4).

Recorre de punta a punta, con JWT reales y sin ``client_as``, la secuencia del
Roadmap: registro, login, perfil (creación y edición), servicio, búsqueda,
solicitud, presupuesto, aceptación, finalización, valoración y consulta de
valoraciones, con participación de cliente, profesional y administrador.

Las expectativas se derivan de contratos aprobados:

- ``docs/contratos-seguridad.md``: RF-01 (registro/login), roles, 401/403/409
  y la matriz de autorización (incluida RF-09).
- ``docs/contratos-modulos.md``: RF-03 (edición de perfil), RF-04 (servicios),
  RF-05 (búsqueda y consulta de valoraciones), RF-06 (solicitud), RF-07
  (presupuesto) y RF-08 (transiciones).
- ``AGENTS.md`` §7: estados de ``Solicitud``.

Decisiones y limitaciones registradas por la guía 5.2:

- El origen de la identidad administrativa es la migración inicial
  (``ADMIN_EMAIL`` / ``ADMIN_PASSWORD_HASH``); ``POST /registro`` no acepta el
  rol ``administrador``.
- La contraseña en texto plano del administrador de testing no está
  documentada en el repositorio. La prueba fija un hash bcrypt conocido sobre
  la fila sembrada dentro de la transacción de ``db_session`` (que se revierte
  al terminar) y luego realiza un ``POST /login`` real: el token siempre es un
  JWT real.
- La operación administrativa del recorrido es
  ``PATCH /servicios/{id}/desactivar`` (contrato aprobado en
  ``docs/contratos-modulos.md``); queda pendiente de ratificación del líder
  técnico, según la guía 5.2.
- Los pasos de edición de perfil (RF-03) y de consulta de valoraciones de
  profesionales (RF-05) estaban marcados como bloqueados en la versión
  original de esta prueba; la incorporación de ``PATCH /perfiles/{perfil_id}``
  y ``GET /perfiles/{perfil_id}/valoraciones`` con contrato e implementación
  permite ejecutarlos aquí.

Todos los datos viven en la transacción de ``db_session`` y se revierten al
terminar; los usuarios usan emails únicos por ejecución y el limiter de
``/login`` y ``/registro`` se limpia alrededor de cada prueba.
"""

from __future__ import annotations

import json
from collections.abc import Generator, Mapping
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.rate_limit import limiter
from app.core.security import decode_access_token, hash_password
from app.models import Categoria, PerfilProfesional, Servicio, Solicitud, Usuario

PASSWORD = "secreto123"
# Contraseña de prueba usada solo dentro de la transacción revertida.
PASSWORD_ADMIN = "admin-de-prueba-123"
LOCALIDAD = "Posadas"


@pytest.fixture(autouse=True)
def aislar_limiter() -> Generator[None, None, None]:
    """Deja el limiter limpio y habilitado alrededor de cada prueba."""
    limiter.reset()
    limiter.enabled = True
    try:
        yield
    finally:
        limiter.reset()
        limiter.enabled = True


def assert_sin_secretos(cuerpo: Mapping[str, object]) -> None:
    """Ninguna respuesta pública expone credenciales ni hashes."""
    assert "password" not in cuerpo
    assert "password_hash" not in cuerpo
    texto = json.dumps(cuerpo, ensure_ascii=False, default=str)
    assert PASSWORD not in texto
    assert PASSWORD_ADMIN not in texto


def crear_categoria(db: Session) -> Categoria:
    """Crea una categoría activa aislada para poder publicar el servicio."""
    categoria = Categoria(nombre=f"E2E {uuid4().hex[:8]}", activa=True)
    db.add(categoria)
    db.flush()
    return categoria


def registrar(client: TestClient, email: str, rol: str) -> dict[str, object]:
    """Registra un usuario por POST /registro y valida su respuesta pública."""
    response = client.post(
        "/registro",
        json={"email": email, "password": PASSWORD, "rol": rol},
    )

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["id"], int)
    assert body["email"] == email
    assert body["rol"] == rol
    assert body["activo"] is True
    assert_sin_secretos(body)
    return body


def iniciar_sesion(client: TestClient, email: str, password: str = PASSWORD) -> str:
    """Hace login por POST /login y devuelve el JWT real."""
    response = client.post(
        "/login",
        json={"email": email, "password": password},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str)
    assert body["access_token"]
    assert set(body) == {"access_token", "token_type"}
    return body["access_token"]


def con_token(token: str) -> dict[str, str]:
    """Arma el header Authorization con el token indicado."""
    return {"Authorization": f"Bearer {token}"}


def test_e2e_flujo_completo_con_tokens_reales(
    client_with_db: TestClient,
    db_session: Session,
) -> None:
    """Secuencia completa del Roadmap con JWT reales de los tres roles."""
    # --- Identidad administrativa: solo puede venir de la migración (RF-01) ---
    rol_admin_rechazado = client_with_db.post(
        "/registro",
        json={
            "email": f"admin-{uuid4().hex[:8]}@example.com",
            "password": PASSWORD,
            "rol": "administrador",
        },
    )
    assert rol_admin_rechazado.status_code == 422

    categoria = crear_categoria(db_session)

    # --- Profesional: registro y login (RF-01) ---
    email_profesional = f"profesional-{uuid4().hex[:12]}@example.com"
    registro_profesional = registrar(client_with_db, email_profesional, "profesional")
    token_profesional = iniciar_sesion(client_with_db, email_profesional)
    claims_profesional = decode_access_token(token_profesional)
    assert claims_profesional["sub"] == str(registro_profesional["id"])
    assert claims_profesional["rol"] == "profesional"

    # --- Perfil profesional: creación (RF-03) ---
    perfil = client_with_db.post(
        "/perfiles",
        json={
            "nombre": "Profesional E2E",
            "localidad": LOCALIDAD,
            "presentacion": "Servicio de prueba del recorrido E2E",
        },
        headers=con_token(token_profesional),
    )
    assert perfil.status_code == 201
    cuerpo_perfil = perfil.json()
    assert isinstance(cuerpo_perfil["id"], int)
    assert cuerpo_perfil["nombre"] == "Profesional E2E"
    assert cuerpo_perfil["localidad"] == LOCALIDAD
    assert_sin_secretos(cuerpo_perfil)

    # --- Edición del perfil propio (RF-03) ---
    perfil_id = cuerpo_perfil["id"]
    edicion = client_with_db.patch(
        f"/perfiles/{perfil_id}",
        json={"nombre": "Profesional E2E Editado", "telefono": "3764000000"},
        headers=con_token(token_profesional),
    )
    assert edicion.status_code == 200
    cuerpo_edicion = edicion.json()
    assert cuerpo_edicion["id"] == perfil_id
    assert cuerpo_edicion["nombre"] == "Profesional E2E Editado"
    assert cuerpo_edicion["telefono"] == "3764000000"
    # Los campos omitidos conservan su valor.
    assert cuerpo_edicion["localidad"] == LOCALIDAD
    assert cuerpo_edicion["presentacion"] == "Servicio de prueba del recorrido E2E"
    assert_sin_secretos(cuerpo_edicion)

    # Un perfil inexistente responde 404 con el mismo detalle que uno ajeno.
    perfil_inexistente = client_with_db.patch(
        "/perfiles/999999999",
        json={"nombre": "Otro nombre"},
        headers=con_token(token_profesional),
    )
    assert perfil_inexistente.status_code == 404
    assert perfil_inexistente.json() == {"detail": "Perfil no encontrado"}

    # Un perfil recién creado todavía no tiene valoraciones (RF-05).
    valoraciones_vacias = client_with_db.get(
        f"/perfiles/{perfil_id}/valoraciones",
        headers=con_token(token_profesional),
    )
    assert valoraciones_vacias.status_code == 200
    assert valoraciones_vacias.json() == []

    # --- Publicación del servicio (RF-04) ---
    servicio = client_with_db.post(
        "/servicios",
        json={
            "titulo": "Instalación eléctrica E2E",
            "descripcion": "Cambio de tablero y tomacorrientes",
            "categoria_id": categoria.id,
        },
        headers=con_token(token_profesional),
    )
    assert servicio.status_code == 201
    cuerpo_servicio = servicio.json()
    servicio_id = cuerpo_servicio["id"]
    assert isinstance(servicio_id, int)
    assert cuerpo_servicio["categoria_id"] == categoria.id
    assert cuerpo_servicio["condiciones"] is None
    assert cuerpo_servicio["activo"] is True
    assert_sin_secretos(cuerpo_servicio)

    # --- Cliente: registro y login (RF-01) ---
    email_cliente = f"cliente-{uuid4().hex[:12]}@example.com"
    registro_cliente = registrar(client_with_db, email_cliente, "cliente")
    token_cliente = iniciar_sesion(client_with_db, email_cliente)
    claims_cliente = decode_access_token(token_cliente)
    assert claims_cliente["sub"] == str(registro_cliente["id"])
    assert claims_cliente["rol"] == "cliente"

    # --- Búsqueda de servicios (RF-05) ---
    sin_token = client_with_db.get("/servicios")
    assert sin_token.status_code == 401
    assert sin_token.headers["www-authenticate"] == "Bearer"

    busqueda = client_with_db.get(
        "/servicios",
        params={"localidad": LOCALIDAD.lower()},
        headers=con_token(token_cliente),
    )
    assert busqueda.status_code == 200
    encontrados = busqueda.json()
    assert isinstance(encontrados, list)
    assert servicio_id in [item["id"] for item in encontrados]
    assert all(item["activo"] is True for item in encontrados)

    # --- Solicitud de presupuesto (RF-06) ---
    solicitud = client_with_db.post(
        "/solicitudes",
        json={"servicio_id": servicio_id, "mensaje": "Necesito un presupuesto"},
        headers=con_token(token_cliente),
    )
    assert solicitud.status_code == 201
    cuerpo_solicitud = solicitud.json()
    solicitud_id = cuerpo_solicitud["id"]
    assert isinstance(solicitud_id, int)
    assert cuerpo_solicitud["cliente_id"] == registro_cliente["id"]
    assert cuerpo_solicitud["servicio_id"] == servicio_id
    assert cuerpo_solicitud["monto_presupuesto"] is None
    assert cuerpo_solicitud["fecha_reunion"] is None
    assert cuerpo_solicitud["estado"] == "pendiente"
    assert_sin_secretos(cuerpo_solicitud)

    # --- Presupuesto del profesional dueño (RF-07) ---
    fecha_reunion = "2026-12-20T15:00:00-03:00"
    presupuesto = client_with_db.patch(
        f"/solicitudes/{solicitud_id}/presupuesto",
        json={"monto_presupuesto": "1500.00", "fecha_reunion": fecha_reunion},
        headers=con_token(token_profesional),
    )
    assert presupuesto.status_code == 200
    cuerpo_presupuesto = presupuesto.json()
    assert cuerpo_presupuesto["estado"] == "presupuestada"
    assert Decimal(str(cuerpo_presupuesto["monto_presupuesto"])) == Decimal("1500.00")
    assert cuerpo_presupuesto["fecha_reunion"] is not None
    assert_sin_secretos(cuerpo_presupuesto)

    # --- Permisos y estados sin mutar la solicitud (contratos aprobados) ---
    profesional_acepta = client_with_db.patch(
        f"/solicitudes/{solicitud_id}/aceptar",
        headers=con_token(token_profesional),
    )
    assert profesional_acepta.status_code == 403
    assert profesional_acepta.json() == {"detail": "No tenés permisos para esta acción"}

    sin_token_aceptar = client_with_db.patch(f"/solicitudes/{solicitud_id}/aceptar")
    assert sin_token_aceptar.status_code == 401
    assert sin_token_aceptar.headers["www-authenticate"] == "Bearer"

    finalizar_antes_de_aceptar = client_with_db.patch(
        f"/solicitudes/{solicitud_id}/finalizar",
        headers=con_token(token_profesional),
    )
    assert finalizar_antes_de_aceptar.status_code == 409
    assert finalizar_antes_de_aceptar.json() == {
        "detail": "La solicitud no puede finalizarse en su estado actual"
    }

    # --- Aceptación del cliente dueño (RF-08) ---
    aceptar = client_with_db.patch(
        f"/solicitudes/{solicitud_id}/aceptar",
        headers=con_token(token_cliente),
    )
    assert aceptar.status_code == 200
    cuerpo_aceptada = aceptar.json()
    assert cuerpo_aceptada["estado"] == "aceptada"
    assert (
        cuerpo_aceptada["monto_presupuesto"] == cuerpo_presupuesto["monto_presupuesto"]
    )
    assert_sin_secretos(cuerpo_aceptada)

    # --- Finalización del profesional dueño (RF-08) ---
    finalizar = client_with_db.patch(
        f"/solicitudes/{solicitud_id}/finalizar",
        headers=con_token(token_profesional),
    )
    assert finalizar.status_code == 200
    cuerpo_finalizada = finalizar.json()
    assert cuerpo_finalizada["estado"] == "finalizada"
    assert_sin_secretos(cuerpo_finalizada)

    # --- Valoración del cliente dueño, una sola vez (RF-09) ---
    puntaje_invalido = client_with_db.post(
        f"/solicitudes/{solicitud_id}/valoracion",
        json={"puntaje": 6, "comentario": "Comentario valido"},
        headers=con_token(token_cliente),
    )
    assert puntaje_invalido.status_code == 422

    valoracion = client_with_db.post(
        f"/solicitudes/{solicitud_id}/valoracion",
        json={"puntaje": 5, "comentario": "Trabajo impecable"},
        headers=con_token(token_cliente),
    )
    assert valoracion.status_code == 201
    cuerpo_valoracion = valoracion.json()
    assert cuerpo_valoracion["solicitud_id"] == solicitud_id
    assert cuerpo_valoracion["puntaje"] == 5
    assert cuerpo_valoracion["comentario"] == "Trabajo impecable"
    assert cuerpo_valoracion["fecha"] is not None
    assert_sin_secretos(cuerpo_valoracion)

    valoracion_repetida = client_with_db.post(
        f"/solicitudes/{solicitud_id}/valoracion",
        json={"puntaje": 1, "comentario": "Intento duplicado"},
        headers=con_token(token_cliente),
    )
    assert valoracion_repetida.status_code == 409
    assert valoracion_repetida.json() == {"detail": "La solicitud ya fue valorada"}

    # --- Consulta de valoraciones del profesional (RF-05) ---
    sin_token_valoraciones = client_with_db.get(f"/perfiles/{perfil_id}/valoraciones")
    assert sin_token_valoraciones.status_code == 401
    assert sin_token_valoraciones.headers["www-authenticate"] == "Bearer"

    valoraciones = client_with_db.get(
        f"/perfiles/{perfil_id}/valoraciones",
        headers=con_token(token_cliente),
    )
    assert valoraciones.status_code == 200
    lista_valoraciones = valoraciones.json()
    assert isinstance(lista_valoraciones, list)
    assert len(lista_valoraciones) == 1
    assert lista_valoraciones[0]["puntaje"] == 5
    assert lista_valoraciones[0]["comentario"] == "Trabajo impecable"
    assert lista_valoraciones[0]["fecha"] is not None
    # Solo expone puntaje, comentario y fecha; sin identificadores internos.
    assert set(lista_valoraciones[0]) == {"puntaje", "comentario", "fecha"}

    valoraciones_inexistente = client_with_db.get(
        "/perfiles/999999999/valoraciones",
        headers=con_token(token_cliente),
    )
    assert valoraciones_inexistente.status_code == 404
    assert valoraciones_inexistente.json() == {"detail": "Perfil no encontrado"}

    # --- Administrador: identidad de la migración, login real (RF-01) ---
    administrador = db_session.scalars(
        select(Usuario).where(Usuario.rol == "administrador")
    ).first()
    assert administrador is not None, (
        "La base de pruebas no tiene el usuario administrador sembrado por la "
        "migración inicial (ADMIN_EMAIL / ADMIN_PASSWORD_HASH)."
    )
    assert administrador.activo is True
    administrador.password_hash = hash_password(PASSWORD_ADMIN)
    db_session.flush()
    token_admin = iniciar_sesion(client_with_db, administrador.email, PASSWORD_ADMIN)
    claims_admin = decode_access_token(token_admin)
    assert claims_admin["sub"] == str(administrador.id)
    assert claims_admin["rol"] == "administrador"

    # --- Desactivación del servicio (RF-04) ---
    cliente_desactiva = client_with_db.patch(
        f"/servicios/{servicio_id}/desactivar",
        headers=con_token(token_cliente),
    )
    assert cliente_desactiva.status_code == 403
    assert cliente_desactiva.json() == {"detail": "No tenés permisos para esta acción"}

    desactivar = client_with_db.patch(
        f"/servicios/{servicio_id}/desactivar",
        headers=con_token(token_admin),
    )
    assert desactivar.status_code == 200
    cuerpo_desactivado = desactivar.json()
    assert cuerpo_desactivado["id"] == servicio_id
    assert cuerpo_desactivado["activo"] is False
    assert_sin_secretos(cuerpo_desactivado)

    busqueda_final = client_with_db.get(
        "/servicios",
        params={"localidad": LOCALIDAD},
        headers=con_token(token_cliente),
    )
    assert busqueda_final.status_code == 200
    assert servicio_id not in [item["id"] for item in busqueda_final.json()]

    # --- Persistencia de los estados finales ---
    solicitud_db = db_session.get(Solicitud, solicitud_id)
    assert solicitud_db is not None
    assert solicitud_db.estado == "finalizada"
    assert solicitud_db.valoracion is not None
    assert solicitud_db.valoracion.puntaje == 5

    servicio_db = db_session.get(Servicio, servicio_id)
    assert servicio_db is not None
    assert servicio_db.activo is False

    perfil_db = db_session.get(PerfilProfesional, perfil_id)
    assert perfil_db is not None
    assert perfil_db.nombre == "Profesional E2E Editado"
    assert perfil_db.telefono == "3764000000"
