"""Endpoints de Solicitudes: RF-06 (solicitar presupuesto sobre un servicio activo)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedUser, require_role
from app.db.session import get_db
from app.models import Solicitud
from app.schemas.solicitudes import SolicitudCreate, SolicitudResponse
from app.services.solicitudes import (
    ServicioNoDisponibleError,
    crear_solicitud as crear_solicitud_service,
)

router = APIRouter(prefix="/solicitudes", tags=["solicitudes"])

DbSession = Annotated[Session, Depends(get_db)]
ClienteUser = Annotated[AuthenticatedUser, Depends(require_role("cliente"))]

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
