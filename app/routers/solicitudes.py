"""Endpoints de Solicitudes: RF-06, RF-07 y RF-08."""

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
    aceptar_solicitud as aceptar_solicitud_service,
    crear_solicitud as crear_solicitud_service,
    finalizar_solicitud as finalizar_solicitud_service,
    listar_solicitudes_propias as listar_solicitudes_propias_service,
    obtener_solicitud_propia as obtener_solicitud_propia_service,
    rechazar_solicitud as rechazar_solicitud_service,
    responder_presupuesto as responder_presupuesto_service,
)
from app.services.transiciones import TransicionInvalidaError

router = APIRouter(prefix="/solicitudes", tags=["solicitudes"])

DbSession = Annotated[Session, Depends(get_db)]
ClienteUser = Annotated[AuthenticatedUser, Depends(require_role("cliente"))]
# Solo cliente y profesional consultan sus propias solicitudes.
UsuarioSolicitudes = Annotated[
    AuthenticatedUser,
    Depends(require_role("cliente", "profesional")),
]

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


@router.get("", response_model=list[SolicitudResponse])
def listar_mis_solicitudes(
    db: DbSession,
    usuario: UsuarioSolicitudes,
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
    usuario: UsuarioSolicitudes,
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


@router.patch(
    "/{solicitud_id}/aceptar",
    response_model=SolicitudResponse,
)
def aceptar_solicitud(
    solicitud_id: int,
    db: DbSession,
    cliente: ClienteUser,
) -> Solicitud:
    """Un cliente acepta un presupuesto de su propia solicitud (RF-08)."""
    try:
        return aceptar_solicitud_service(db, usuario_id=cliente.id, solicitud_id=solicitud_id)
    except SolicitudNoEncontradaError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Solicitud no encontrada",
        ) from None
    except TransicionInvalidaError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La solicitud no puede aceptarse en su estado actual",
        ) from None


@router.patch(
    "/{solicitud_id}/rechazar",
    response_model=SolicitudResponse,
)
def rechazar_solicitud(
    solicitud_id: int,
    db: DbSession,
    cliente: ClienteUser,
) -> Solicitud:
    """Un cliente rechaza un presupuesto de su propia solicitud (RF-08)."""
    try:
        return rechazar_solicitud_service(db, usuario_id=cliente.id, solicitud_id=solicitud_id)
    except SolicitudNoEncontradaError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Solicitud no encontrada",
        ) from None
    except TransicionInvalidaError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La solicitud no puede rechazarse en su estado actual",
        ) from None


@router.patch(
    "/{solicitud_id}/finalizar",
    response_model=SolicitudResponse,
)
def finalizar_solicitud(
    solicitud_id: int,
    db: DbSession,
    profesional: ProfesionalUser,
) -> Solicitud:
    """Un profesional finaliza una solicitud aceptada de su servicio (RF-08)."""
    try:
        return finalizar_solicitud_service(db, usuario_id=profesional.id, solicitud_id=solicitud_id)
    except SolicitudNoEncontradaError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Solicitud no encontrada",
        ) from None
    except TransicionInvalidaError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La solicitud no puede finalizarse en su estado actual",
        ) from None
