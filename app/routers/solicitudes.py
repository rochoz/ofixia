"""Endpoints de Solicitudes: RF-06 (solicitar presupuesto sobre un servicio activo)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedUser, require_role
from app.db.session import get_db
from app.models import Servicio, Solicitud
from app.schemas.solicitudes import SolicitudCreate, SolicitudResponse

router = APIRouter(prefix="/solicitudes", tags=["solicitudes"])

DbSession = Annotated[Session, Depends(get_db)]
ClienteUser = Annotated[AuthenticatedUser, Depends(require_role("cliente"))]

ESTADO_INICIAL = "pendiente"


@router.post("", status_code=status.HTTP_201_CREATED, response_model=SolicitudResponse)
def crear_solicitud(
    body: SolicitudCreate,
    db: DbSession,
    cliente: ClienteUser,
) -> Solicitud:
    """Un cliente pide presupuesto sobre un servicio activo; nace en 'pendiente'."""
    servicio = db.get(Servicio, body.servicio_id)
    if servicio is None or not servicio.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Servicio no encontrado",
        )

    solicitud = Solicitud(
        cliente_id=cliente.id,
        servicio_id=servicio.id,
        mensaje=body.mensaje,
        estado=ESTADO_INICIAL,
    )
    db.add(solicitud)
    db.commit()
    db.refresh(solicitud)
    return solicitud
