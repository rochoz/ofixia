"""Esquemas Pydantic del módulo Solicitudes (RF-06)."""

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
