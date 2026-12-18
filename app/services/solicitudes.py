"""Operaciones de dominio para Solicitudes (RF-06, RF-07, RF-08)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.models import PerfilProfesional, Servicio, Solicitud
from app.services.transiciones import validar_transicion

ESTADO_INICIAL = "pendiente"
ESTADO_PRESUPUESTADA = "presupuestada"
ESTADO_ACEPTADA = "aceptada"
ESTADO_RECHAZADA = "rechazada"
ESTADO_FINALIZADA = "finalizada"


class ServicioNoDisponibleError(Exception):
    """Raised when the requested service does not exist or is inactive."""


class SolicitudNoEncontradaError(Exception):
    """La solicitud no existe o no pertenece al usuario."""


def _rollback_local(db: Session) -> None:
    """Rollback ante error de persistencia; no oculta la excepcion original."""
    try:
        db.rollback()
    except SQLAlchemyError:
        # Si la sesion ya esta inutilizable, el cierre posterior la limpiara.
        pass


def _obtener_solicitud_para_cliente(
    db: Session, *, usuario_id: int, solicitud_id: int, bloquear: bool = False
) -> Solicitud:
    """Return a request owned by the authenticated client or raise 404-domain error."""
    stmt = select(Solicitud).where(Solicitud.id == solicitud_id)
    if bloquear:
        # Lock only the Solicitud row to avoid FOR UPDATE on nullable outer joins.
        stmt = stmt.with_for_update(of=Solicitud)
    solicitud = db.execute(stmt).scalar_one_or_none()
    if solicitud is None or solicitud.cliente_id != usuario_id:
        # No mutation: no rollback here. In request sessions get_db() closes/rolls back;
        # in SAVEPOINT tests rollback would revert fixtures.
        raise SolicitudNoEncontradaError
    return solicitud


def _obtener_solicitud_para_profesional(
    db: Session, *, usuario_id: int, solicitud_id: int, bloquear: bool = False
) -> Solicitud:
    """Return a request owned by the authenticated service professional or raise 404."""
    stmt = select(Solicitud).where(Solicitud.id == solicitud_id)
    if bloquear:
        # Lock only the Solicitud row; load ownership graph in separate SELECTs.
        stmt = stmt.with_for_update(of=Solicitud)
    stmt = stmt.options(selectinload(Solicitud.servicio).selectinload(Servicio.perfil))
    solicitud = db.execute(stmt).scalar_one_or_none()
    if solicitud is None or solicitud.servicio.perfil.usuario_id != usuario_id:
        # No mutation: no rollback here. In request sessions get_db() closes/rolls back;
        # in SAVEPOINT tests rollback would revert fixtures.
        raise SolicitudNoEncontradaError
    return solicitud


def _aplicar_transicion(
    db: Session,
    solicitud: Solicitud,
    nuevo_estado: str,
    *,
    cambios: dict[str, object] | None = None,
) -> Solicitud:
    """Validate and persist a state transition.

    - Validacion antes de mutar: si falla (409 de dominio) no se modifica la fila.
      No se hace rollback aqui para no revertir fixtures en sesiones SAVEPOINT de
      tests; en request real get_db() cierra la sesion al final y libera tx/lock.
    - Error de persistencia (commit): rollback explicito para limpiar estado
      fallido y liberar locks antes del cierre de sesion.
    """
    validar_transicion(solicitud.estado, nuevo_estado)

    try:
        if cambios:
            for campo, valor in cambios.items():
                setattr(solicitud, campo, valor)
        solicitud.estado = nuevo_estado
        db.commit()
    except SQLAlchemyError:
        _rollback_local(db)
        raise
    db.refresh(solicitud)
    return solicitud


def crear_solicitud(
    db: Session,
    *,
    cliente_id: int,
    servicio_id: int,
    mensaje: str,
) -> Solicitud:
    """Create a pending request for an active service.

    The caller supplies the authenticated user's id, not a value from the
    request body. This service owns the service lookup and transaction.
    """
    servicio = db.get(Servicio, servicio_id)
    if servicio is None or not servicio.activo:
        raise ServicioNoDisponibleError

    solicitud = Solicitud(
        cliente_id=cliente_id,
        servicio_id=servicio.id,
        mensaje=mensaje,
        estado=ESTADO_INICIAL,
    )
    db.add(solicitud)
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    db.refresh(solicitud)
    return solicitud


def listar_solicitudes_propias(
    db: Session,
    *,
    usuario_id: int,
    rol: str,
) -> list[Solicitud]:
    """Devuelve las solicitudes del usuario segun su rol.

    El cliente ve las que creo; el profesional, las recibidas en sus servicios.
    """
    query = select(Solicitud).order_by(Solicitud.id.desc())
    if rol == "cliente":
        query = query.where(Solicitud.cliente_id == usuario_id)
    elif rol == "profesional":
        query = (
            query.join(Solicitud.servicio)
            .join(Servicio.perfil)
            .where(PerfilProfesional.usuario_id == usuario_id)
        )
    else:
        raise ValueError(f"Rol no soportado para consultar solicitudes: {rol}")
    return list(db.scalars(query).all())


def obtener_solicitud_propia(
    db: Session,
    *,
    solicitud_id: int,
    usuario_id: int,
    rol: str,
) -> Solicitud:
    """Devuelve una solicitud del usuario o lanza SolicitudNoEncontradaError."""
    if rol not in ("cliente", "profesional"):
        raise ValueError(f"Rol no soportado para consultar solicitudes: {rol}")

    solicitud = db.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise SolicitudNoEncontradaError

    if rol == "cliente":
        es_propia = solicitud.cliente_id == usuario_id
    elif rol == "profesional":
        es_propia = solicitud.servicio.perfil.usuario_id == usuario_id
    else:
        raise ValueError(f"Rol no soportado para consultar solicitudes: {rol}")

    if not es_propia:
        raise SolicitudNoEncontradaError
    return solicitud


def responder_presupuesto(
    db: Session,
    *,
    usuario_id: int,
    solicitud_id: int,
    monto_presupuesto: Decimal,
    fecha_reunion: datetime | None,
) -> Solicitud:
    """Respond to a pending request with a budget (RF-07).

    Ownership is resolved from the authenticated professional: the request must
    belong to a service whose profile owner is ``usuario_id``. A missing request
    and a request belonging to another professional both raise
    ``SolicitudNoEncontradaError`` so the API can answer 404 without revealing
    the resource exists. The state transition is validated before mutating.
    """
    solicitud = _obtener_solicitud_para_profesional(
        db, usuario_id=usuario_id, solicitud_id=solicitud_id, bloquear=True
    )
    return _aplicar_transicion(
        db,
        solicitud,
        ESTADO_PRESUPUESTADA,
        cambios={
            "monto_presupuesto": monto_presupuesto,
            "fecha_reunion": fecha_reunion,
        },
    )


def aceptar_solicitud(db: Session, *, usuario_id: int, solicitud_id: int) -> Solicitud:
    """Accept a quoted request as its owning client (RF-08)."""
    solicitud = _obtener_solicitud_para_cliente(
        db, usuario_id=usuario_id, solicitud_id=solicitud_id, bloquear=True
    )
    return _aplicar_transicion(db, solicitud, ESTADO_ACEPTADA)


def rechazar_solicitud(db: Session, *, usuario_id: int, solicitud_id: int) -> Solicitud:
    """Reject a quoted request as its owning client (RF-08)."""
    solicitud = _obtener_solicitud_para_cliente(
        db, usuario_id=usuario_id, solicitud_id=solicitud_id, bloquear=True
    )
    return _aplicar_transicion(db, solicitud, ESTADO_RECHAZADA)


def finalizar_solicitud(db: Session, *, usuario_id: int, solicitud_id: int) -> Solicitud:
    """Mark an accepted request as finished as the owning professional (RF-08)."""
    solicitud = _obtener_solicitud_para_profesional(
        db, usuario_id=usuario_id, solicitud_id=solicitud_id, bloquear=True
    )
    return _aplicar_transicion(db, solicitud, ESTADO_FINALIZADA)
