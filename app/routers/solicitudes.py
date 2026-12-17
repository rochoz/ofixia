"""Endpoints de Solicitudes: RF-06 (crear) y RF-07 (responder con presupuesto)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedUser, require_role
from app.db.session import get_db
from app.models import Solicitud
from app.schemas.solicitudes import (
    SolicitudCreate,
    SolicitudPresupuesto,
    SolicitudResponse,
)
from app.services.solicitudes import (
    ServicioNoDisponibleError,
    SolicitudNoEncontradaError,
    crear_solicitud as crear_solicitud_service,
    responder_presupuesto as responder_presupuesto_service,
)
from app.services.transiciones import TransicionInvalidaError

router = APIRouter(prefix="/solicitudes", tags=["solicitudes"])

DbSession = Annotated[Session, Depends(get_db)]
ClienteUser = Annotated[AuthenticatedUser, Depends(require_role("cliente"))]
ProfesionalUser = Annotated[AuthenticatedUser, Depends(require_role("profesional"))]

@router.post("", status_code=status.HTTP_201_CREATED, response_model=SolicitudResponse)
def crear_solicitud(
    body: SolicitudCreate,
    db: DbSession,
    cliente: ClienteUser,
) -> Solicitud:
    """Un cliente pide presupuesto sobre un servicio activo; nace en 'pendiente'."""
    try:
        return crear_solicitud_service(
            db,
            cliente_id=cliente.id,
            servicio_id=body.servicio_id,
            mensaje=body.mensaje,
        )
    except ServicioNoDisponibleError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Servicio no encontrado",
        ) from None


@router.patch(
    "/{solicitud_id}/presupuesto",
    response_model=SolicitudResponse,
)
def responder_presupuesto(
    solicitud_id: int,
    body: SolicitudPresupuesto,
    db: DbSession,
    profesional: ProfesionalUser,
) -> Solicitud:
    """Un profesional responde una solicitud pendiente con presupuesto (RF-07).

    La solicitud debe pertenecer a un servicio del profesional autenticado.
    Solicitudes inexistentes o ajenas devuelven 404 para no revelar existencia.
    """
    try:
        return responder_presupuesto_service(
            db,
            usuario_id=profesional.id,
            solicitud_id=solicitud_id,
            monto_presupuesto=body.monto_presupuesto,
            fecha_reunion=body.fecha_reunion,
        )
    except SolicitudNoEncontradaError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Solicitud no encontrada",
        ) from None
    except TransicionInvalidaError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La solicitud no puede presupuestarse en su estado actual",
        ) from None
