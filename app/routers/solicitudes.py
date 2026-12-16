"""Endpoints de Solicitudes: RF-06 (solicitar presupuesto sobre un servicio activo)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import (
    AuthenticatedUser,
    get_current_user,
    require_role,
)
from app.db.session import get_db
from app.models import Solicitud
from app.schemas.solicitudes import SolicitudCreate, SolicitudResponse
from app.services.solicitudes import (
    ServicioNoDisponibleError,
    SolicitudNoEncontradaError,
    crear_solicitud as crear_solicitud_service,
    listar_solicitudes_propias as listar_solicitudes_propias_service,
    obtener_solicitud_propia as obtener_solicitud_propia_service,
)

router = APIRouter(prefix="/solicitudes", tags=["solicitudes"])

DbSession = Annotated[Session, Depends(get_db)]
ClienteUser = Annotated[AuthenticatedUser, Depends(require_role("cliente"))]
# Cualquiera de los dos roles puede consultar sus solicitudes propias.
UsuarioAutenticado = Annotated[AuthenticatedUser, Depends(get_current_user)]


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


@router.get("", response_model=list[SolicitudResponse])
def listar_mis_solicitudes(
    db: DbSession,
    usuario: UsuarioAutenticado,
) -> list[Solicitud]:
    """Lista las solicitudes propias segun el rol del usuario autenticado."""
    return listar_solicitudes_propias_service(
        db,
        usuario_id=usuario.id,
        rol=usuario.rol,
    )


@router.get("/{solicitud_id}", response_model=SolicitudResponse)
def obtener_mi_solicitud(
    solicitud_id: int,
    db: DbSession,
    usuario: UsuarioAutenticado,
) -> Solicitud:
    """Devuelve una solicitud propia; 404 si no existe o es de otro usuario."""
    try:
        return obtener_solicitud_propia_service(
            db,
            solicitud_id=solicitud_id,
            usuario_id=usuario.id,
            rol=usuario.rol,
        )
    except SolicitudNoEncontradaError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Solicitud no encontrada",
        ) from None
