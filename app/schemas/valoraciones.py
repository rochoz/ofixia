"""Esquemas Pydantic del módulo Valoraciones (RF-09)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ValoracionCreate(BaseModel):
    """Cuerpo de POST /solicitudes/{id}/valoracion.

    La solicitud sale de la ruta y el cliente del usuario autenticado, por eso
    no se aceptan otros campos en el cuerpo (extra="forbid").
    """

    model_config = ConfigDict(extra="forbid")

    puntaje: int = Field(ge=1, le=5)
    comentario: str | None = None

    @field_validator("comentario")
    @classmethod
    def comentario_vacio_es_none(cls, value: str | None) -> str | None:
        """Guarda un comentario vacío o de solo espacios como sin comentario."""
        if value is None:
            return None
        limpio = value.strip()
        return limpio or None


class ValoracionResponse(BaseModel):
    """Representación pública de una valoración."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    solicitud_id: int
    puntaje: int
    comentario: str | None
    fecha: datetime
