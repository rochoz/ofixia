"""Endpoints de Valoraciones: RF-09 (valorar una solicitud finalizada)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedUser, require_role
from app.db.session import get_db
from app.models import Valoracion
from app.schemas.valoraciones import ValoracionCreate, ValoracionResponse
from app.services.solicitudes import SolicitudNoEncontradaError
from app.services.valoraciones import (
    SolicitudNoFinalizadaError,
    ValoracionDuplicadaError,
    valorar_solicitud as valorar_solicitud_service,
)

router = APIRouter(prefix="/solicitudes", tags=["valoraciones"])

DbSession = Annotated[Session, Depends(get_db)]
ClienteUser = Annotated[AuthenticatedUser, Depends(require_role("cliente"))]


@router.post(
    "/{solicitud_id}/valoracion",
    status_code=status.HTTP_201_CREATED,
    response_model=ValoracionResponse,
)
def valorar_solicitud(
    solicitud_id: int,
    body: ValoracionCreate,
    db: DbSession,
    cliente: ClienteUser,
) -> Valoracion:
    """El cliente que creó la solicitud la valora una sola vez, ya finalizada."""
    try:
        return valorar_solicitud_service(
            db,
            cliente_id=cliente.id,
            solicitud_id=solicitud_id,
            puntaje=body.puntaje,
            comentario=body.comentario,
        )
    except SolicitudNoEncontradaError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Solicitud no encontrada",
        ) from None
    except SolicitudNoFinalizadaError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Solo se puede valorar una solicitud finalizada",
        ) from None
    except ValoracionDuplicadaError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La solicitud ya fue valorada",
        ) from None
