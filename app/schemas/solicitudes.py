"""Esquemas Pydantic del módulo Solicitudes (RF-06, RF-07)."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SolicitudCreate(BaseModel):
    """Cuerpo de POST /solicitudes: el servicio y el mensaje del cliente.

    El cliente se toma del usuario autenticado y el estado lo fija el servidor,
    por eso no se aceptan en el cuerpo (extra="forbid").
    """

    model_config = ConfigDict(extra="forbid")

    servicio_id: int = Field(gt=0)
    mensaje: str = Field(min_length=1)

    @field_validator("mensaje")
    @classmethod
    def mensaje_no_vacio(cls, value: str) -> str:
        """Rechaza mensajes vacíos o que solo tienen espacios."""
        limpio = value.strip()
        if not limpio:
            raise ValueError("El mensaje no puede estar vacío")
        return limpio


class SolicitudPresupuesto(BaseModel):
    """Cuerpo de PATCH /solicitudes/{id}/presupuesto (RF-07).

    Solo el profesional dueño del servicio puede responder una solicitud
    pendiente con un presupuesto. El estado lo fija el servidor.
    """

    model_config = ConfigDict(extra="forbid")

    monto_presupuesto: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    fecha_reunion: datetime | None = None


class SolicitudResponse(BaseModel):
    """Representación pública de una solicitud."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    cliente_id: int
    servicio_id: int
    mensaje: str
    monto_presupuesto: Decimal | None
    fecha_reunion: datetime | None
    estado: str
