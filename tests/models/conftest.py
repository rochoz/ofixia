"""Minimal data factories for model integrity tests (task 3.3).

Every factory requires the ``db_session`` fixture from ``tests/conftest.py``
(an isolated PostgreSQL session wrapped in a transaction that is rolled back
on teardown). Constraint violations must be exercised inside
``session.begin_nested()`` (SAVEPOINT): in PostgreSQL a failed statement
aborts the whole transaction, and the shared fixture does not roll back
between assertions inside a single test.

Seeded rows from migration ``20261212_01`` (initial administrator and four
categories) are visible to these tests, so generated values are unique per
call and must never reuse the seeded category names.
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from app.models import (
    Categoria,
    PerfilProfesional,
    Servicio,
    Solicitud,
    Usuario,
    Valoracion,
)


def uniq(prefix: str) -> str:
    """Return a unique suffix so tests never collide with seeds or each other."""
    return f"{prefix}-{uuid4().hex[:10]}"


def crear_categoria(
    session: Session,
    *,
    nombre: str | None = None,
    activa: bool = True,
) -> Categoria:
    """Insert and flush a valid Categoria."""
    categoria = Categoria(nombre=nombre or uniq("categoria"), activa=activa)
    session.add(categoria)
    session.flush()
    return categoria


def crear_usuario(
    session: Session,
    *,
    email: str | None = None,
    rol: str = "cliente",
    activo: bool = True,
) -> Usuario:
    """Insert and flush a valid Usuario."""
    usuario = Usuario(
        email=email or f"{uniq('usuario')}@test.invalid",
        password_hash=uniq("hash"),
        rol=rol,
        activo=activo,
    )
    session.add(usuario)
    session.flush()
    return usuario


def crear_perfil(
    session: Session,
    *,
    usuario: Usuario | None = None,
    nombre: str | None = None,
    presentacion: str | None = None,
    localidad: str | None = None,
    telefono: str | None = None,
) -> PerfilProfesional:
    """Insert and flush a valid PerfilProfesional linked to a Usuario."""
    perfil = PerfilProfesional(
        usuario=usuario or crear_usuario(session, rol="profesional"),
        nombre=nombre or uniq("perfil"),
        presentacion=presentacion,
        localidad=localidad,
        telefono=telefono,
    )
    session.add(perfil)
    session.flush()
    return perfil


def crear_servicio(
    session: Session,
    *,
    perfil: PerfilProfesional | None = None,
    categoria: Categoria | None = None,
    titulo: str | None = None,
    descripcion: str | None = None,
    condiciones: str | None = None,
    activo: bool = True,
) -> Servicio:
    """Insert and flush a valid Servicio linked to a perfil and a categoria."""
    servicio = Servicio(
        perfil=perfil or crear_perfil(session),
        categoria=categoria or crear_categoria(session),
        titulo=titulo or uniq("titulo"),
        descripcion=descripcion or uniq("descripcion"),
        condiciones=condiciones,
        activo=activo,
    )
    session.add(servicio)
    session.flush()
    return servicio


def crear_solicitud(
    session: Session,
    *,
    cliente: Usuario | None = None,
    servicio: Servicio | None = None,
    mensaje: str | None = None,
    monto_presupuesto=None,
    fecha_reunion: datetime | None = None,
    estado: str = "pendiente",
) -> Solicitud:
    """Insert and flush a valid Solicitud (defaults match a pending request)."""
    solicitud = Solicitud(
        cliente=cliente or crear_usuario(session, rol="cliente"),
        servicio=servicio or crear_servicio(session),
        mensaje=mensaje or uniq("mensaje"),
        monto_presupuesto=monto_presupuesto,
        fecha_reunion=fecha_reunion,
        estado=estado,
    )
    session.add(solicitud)
    session.flush()
    return solicitud


def crear_valoracion(
    session: Session,
    *,
    solicitud: Solicitud | None = None,
    puntaje: int = 5,
    comentario: str | None = None,
    fecha: datetime | None = None,
) -> Valoracion:
    """Insert and flush a valid Valoracion for a Solicitud."""
    valoracion = Valoracion(
        solicitud=solicitud or crear_solicitud(session),
        puntaje=puntaje,
        comentario=comentario,
        fecha=fecha or datetime.now(timezone.utc),
    )
    session.add(valoracion)
    session.flush()
    return valoracion
