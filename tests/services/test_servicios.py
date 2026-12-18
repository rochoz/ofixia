"""Service tests for Service RF-04 domain operations (task 3.10).

These tests use the isolated PostgreSQL test database through ``db_session``.
"""

from __future__ import annotations

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import PerfilProfesional, Servicio
from app.services.servicios import (
    CategoriaInactivaError,
    CategoriaNoEncontradaError,
    PerfilNoEncontradoError,
    ServicioNoEncontradoError,
    create_servicio,
    deactivate_servicio,
    update_servicio,
)
from tests.models.conftest import crear_categoria, crear_perfil, crear_usuario


def _perfil_propio(db: Session) -> PerfilProfesional:
    """Create and return a professional profile bound to an active user."""
    usuario = crear_usuario(db, rol="profesional")
    return crear_perfil(db, usuario=usuario)


# ---------------------------------------------------------------------------
# create_servicio
# ---------------------------------------------------------------------------


def test_create_servicio_asocia_perfil_y_categoria_y_queda_activo(
    db_session: Session,
) -> None:
    """The service is created active, linked to the caller's own profile."""
    perfil = _perfil_propio(db_session)
    categoria = crear_categoria(db_session)

    servicio = create_servicio(
        db_session,
        usuario_id=perfil.usuario_id,
        titulo="Pintura interior",
        descripcion="Pintura de ambientes",
        condiciones="Incluye materiales",
        categoria_id=categoria.id,
    )

    assert servicio.id > 0
    assert servicio.perfil_id == perfil.id
    assert servicio.categoria_id == categoria.id
    assert servicio.titulo == "Pintura interior"
    assert servicio.activo is True

    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.perfil_id == perfil.id


def test_create_servicio_sin_perfil_propio_lanza_error(db_session: Session) -> None:
    """A professional without a profile raises the domain error, no row is added."""
    usuario = crear_usuario(db_session, rol="profesional")
    categoria = crear_categoria(db_session)

    with pytest.raises(PerfilNoEncontradoError):
        create_servicio(
            db_session,
            usuario_id=usuario.id,
            titulo="Sin perfil",
            descripcion="Descripción",
            categoria_id=categoria.id,
        )

    assert db_session.query(Servicio).count() == 0


def test_create_servicio_categoria_inexistente_lanza_error(db_session: Session) -> None:
    """A missing category raises before any row is added."""
    perfil = _perfil_propio(db_session)

    with pytest.raises(CategoriaNoEncontradaError):
        create_servicio(
            db_session,
            usuario_id=perfil.usuario_id,
            titulo="Sin categoría",
            descripcion="Descripción",
            categoria_id=999999,
        )

    assert db_session.query(Servicio).count() == 0


def test_create_servicio_categoria_inactiva_lanza_error(db_session: Session) -> None:
    """RF-04: an inactive category rejects publication (Roadmap 3.10)."""
    perfil = _perfil_propio(db_session)
    inactiva = crear_categoria(db_session, activa=False)

    with pytest.raises(CategoriaInactivaError):
        create_servicio(
            db_session,
            usuario_id=perfil.usuario_id,
            titulo="Categoría inactiva",
            descripcion="Descripción",
            categoria_id=inactiva.id,
        )

    assert db_session.query(Servicio).count() == 0


def test_create_servicio_propaga_integrity_error_no_relacionado(
    db_session: Session,
) -> None:
    """A NOT NULL violation is rolled back and propagated as IntegrityError."""
    perfil = _perfil_propio(db_session)
    categoria = crear_categoria(db_session)

    with pytest.raises(IntegrityError) as exc_info:
        create_servicio(
            db_session,
            usuario_id=perfil.usuario_id,
            titulo=None,  # type: ignore[arg-type]
            descripcion="Descripción",
            categoria_id=categoria.id,
        )

    assert not isinstance(exc_info.value, ServicioNoEncontradoError)
    assert db_session.query(Servicio).count() == 0


def test_create_servicio_permite_reutilizar_sesion_tras_error(
    db_session: Session,
) -> None:
    """After a domain error the same session can still create data."""
    categoria = crear_categoria(db_session)

    with pytest.raises(PerfilNoEncontradoError):
        create_servicio(
            db_session,
            usuario_id=999999,
            titulo="Primero",
            descripcion="Descripción",
            categoria_id=categoria.id,
        )

    perfil = _perfil_propio(db_session)
    creada = create_servicio(
        db_session,
        usuario_id=perfil.usuario_id,
        titulo="Después",
        descripcion="Descripción",
        categoria_id=categoria.id,
    )

    assert creada.id > 0
    assert creada.titulo == "Después"


# ---------------------------------------------------------------------------
# update_servicio
# ---------------------------------------------------------------------------


def test_update_servicio_propio_aplica_solo_campos_enviados(
    db_session: Session,
) -> None:
    """Only the provided fields change; omitted ones keep their value."""
    perfil = _perfil_propio(db_session)
    categoria = crear_categoria(db_session)
    servicio = create_servicio(
        db_session,
        usuario_id=perfil.usuario_id,
        titulo="Título original",
        descripcion="Descripción original",
        categoria_id=categoria.id,
    )

    actualizado = update_servicio(
        db_session,
        usuario_id=perfil.usuario_id,
        servicio_id=servicio.id,
        titulo="Título nuevo",
    )

    assert actualizado.id == servicio.id
    assert actualizado.titulo == "Título nuevo"
    assert actualizado.descripcion == "Descripción original"
    assert actualizado.categoria_id == categoria.id
    assert actualizado.activo is True

    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.titulo == "Título nuevo"


def test_update_servicio_condiciones_null_limpia_valor(
    db_session: Session,
) -> None:
    """An explicit None clears condiciones, unlike an omitted argument."""
    perfil = _perfil_propio(db_session)
    categoria = crear_categoria(db_session)
    servicio = create_servicio(
        db_session,
        usuario_id=perfil.usuario_id,
        titulo="Título",
        descripcion="Descripción",
        condiciones="Condiciones originales",
        categoria_id=categoria.id,
    )

    actualizado = update_servicio(
        db_session,
        usuario_id=perfil.usuario_id,
        servicio_id=servicio.id,
        condiciones=None,
    )

    assert actualizado.condiciones is None
    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.condiciones is None


def test_update_servicio_ajeno_lanza_mismo_error_que_inexistente(
    db_session: Session,
) -> None:
    """A foreign service and a missing one raise the same domain error (404 ocultamiento)."""
    dueno = _perfil_propio(db_session)
    categoria = crear_categoria(db_session)
    ajeno = create_servicio(
        db_session,
        usuario_id=dueno.usuario_id,
        titulo="Del dueño",
        descripcion="Descripción",
        categoria_id=categoria.id,
    )
    otro = _perfil_propio(db_session)

    with pytest.raises(ServicioNoEncontradoError):
        update_servicio(
            db_session,
            usuario_id=otro.usuario_id,
            servicio_id=ajeno.id,
            titulo="Intento ajeno",
        )

    with pytest.raises(ServicioNoEncontradoError):
        update_servicio(
            db_session,
            usuario_id=otro.usuario_id,
            servicio_id=999999,
            titulo="Intento inexistente",
        )

    persistido = db_session.get(Servicio, ajeno.id)
    assert persistido is not None
    assert persistido.titulo == "Del dueño"


def test_update_servicio_cambia_a_categoria_activa(db_session: Session) -> None:
    """Reassigning to another active category succeeds and persists."""
    perfil = _perfil_propio(db_session)
    categoria = crear_categoria(db_session)
    otra = crear_categoria(db_session)
    servicio = create_servicio(
        db_session,
        usuario_id=perfil.usuario_id,
        titulo="Título",
        descripcion="Descripción",
        categoria_id=categoria.id,
    )

    actualizado = update_servicio(
        db_session,
        usuario_id=perfil.usuario_id,
        servicio_id=servicio.id,
        categoria_id=otra.id,
    )

    assert actualizado.categoria_id == otra.id
    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.categoria_id == otra.id


def test_update_servicio_categoria_inactiva_no_modifica_nada(
    db_session: Session,
) -> None:
    """An inactive target category raises before any field is mutated."""
    perfil = _perfil_propio(db_session)
    categoria = crear_categoria(db_session)
    inactiva = crear_categoria(db_session, activa=False)
    servicio = create_servicio(
        db_session,
        usuario_id=perfil.usuario_id,
        titulo="Título original",
        descripcion="Descripción original",
        categoria_id=categoria.id,
    )

    with pytest.raises(CategoriaInactivaError):
        update_servicio(
            db_session,
            usuario_id=perfil.usuario_id,
            servicio_id=servicio.id,
            titulo="Título cambiado",
            categoria_id=inactiva.id,
        )

    db_session.expire_all()
    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.titulo == "Título original"
    assert persistido.categoria_id == categoria.id


def test_update_servicio_categoria_inexistente_lanza_error(
    db_session: Session,
) -> None:
    """A missing target category raises and leaves the row untouched."""
    perfil = _perfil_propio(db_session)
    categoria = crear_categoria(db_session)
    servicio = create_servicio(
        db_session,
        usuario_id=perfil.usuario_id,
        titulo="Título original",
        descripcion="Descripción original",
        categoria_id=categoria.id,
    )

    with pytest.raises(CategoriaNoEncontradaError):
        update_servicio(
            db_session,
            usuario_id=perfil.usuario_id,
            servicio_id=servicio.id,
            categoria_id=999999,
        )

    db_session.expire_all()
    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.categoria_id == categoria.id


# ---------------------------------------------------------------------------
# deactivate_servicio
# ---------------------------------------------------------------------------


def _servicio_propio(db: Session) -> tuple[PerfilProfesional, Servicio]:
    """Create a professional profile that owns one active service."""
    perfil = _perfil_propio(db)
    categoria = crear_categoria(db)
    servicio = create_servicio(
        db,
        usuario_id=perfil.usuario_id,
        titulo="Servicio propio",
        descripcion="Descripción propia",
        categoria_id=categoria.id,
    )
    return perfil, servicio


def test_deactivate_servicio_propio_se_desactiva_y_no_elimina_la_fila(
    db_session: Session,
) -> None:
    """The owning professional deactivates its service; the row is kept."""
    perfil, servicio = _servicio_propio(db_session)

    desactivado = deactivate_servicio(
        db_session,
        usuario_id=perfil.usuario_id,
        rol="profesional",
        servicio_id=servicio.id,
    )

    assert desactivado.id == servicio.id
    assert desactivado.activo is False
    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.activo is False


def test_deactivate_servicio_ajeno_e_inexistente_lanza_mismo_error(
    db_session: Session,
) -> None:
    """A foreign service and a missing one raise the same domain error (404 ocultamiento)."""
    _dueno, ajeno = _servicio_propio(db_session)
    otro = _perfil_propio(db_session)

    with pytest.raises(ServicioNoEncontradoError):
        deactivate_servicio(
            db_session,
            usuario_id=otro.usuario_id,
            rol="profesional",
            servicio_id=ajeno.id,
        )

    with pytest.raises(ServicioNoEncontradoError):
        deactivate_servicio(
            db_session,
            usuario_id=otro.usuario_id,
            rol="profesional",
            servicio_id=999999,
        )

    db_session.expire_all()
    persistido = db_session.get(Servicio, ajeno.id)
    assert persistido is not None
    assert persistido.activo is True


def test_deactivate_servicio_como_admin_desactiva_servicio_ajeno(
    db_session: Session,
) -> None:
    """The administrator deactivates any service without owning it."""
    _, servicio = _servicio_propio(db_session)

    desactivado = deactivate_servicio(
        db_session,
        usuario_id=999999,
        rol="administrador",
        servicio_id=servicio.id,
    )

    assert desactivado.activo is False
    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.activo is False


def test_deactivate_servicio_admin_servicio_inexistente_lanza_error(
    db_session: Session,
) -> None:
    """The administrator still gets the not-found error for a missing id."""
    with pytest.raises(ServicioNoEncontradoError):
        deactivate_servicio(
            db_session,
            usuario_id=999999,
            rol="administrador",
            servicio_id=999999,
        )


def test_deactivate_servicio_dos_veces_es_idempotente(db_session: Session) -> None:
    """Deactivating an already inactive service succeeds without error."""
    perfil, servicio = _servicio_propio(db_session)

    primera = deactivate_servicio(
        db_session,
        usuario_id=perfil.usuario_id,
        rol="profesional",
        servicio_id=servicio.id,
    )
    segunda = deactivate_servicio(
        db_session,
        usuario_id=perfil.usuario_id,
        rol="profesional",
        servicio_id=servicio.id,
    )

    assert primera.activo is False
    assert segunda.activo is False
    db_session.expire_all()
    persistido = db_session.get(Servicio, servicio.id)
    assert persistido is not None
    assert persistido.activo is False
