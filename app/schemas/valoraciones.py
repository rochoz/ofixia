"""Esquemas Pydantic del módulo Valoraciones (RF-09 y consulta RF-05)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator


class ValoracionCreate(BaseModel):
    """Cuerpo de POST /solicitudes/{id}/valoracion.

    La solicitud sale de la ruta y el cliente del usuario autenticado, por eso
    no se aceptan otros campos en el cuerpo (extra="forbid").
    """

    model_config = ConfigDict(extra="forbid")

    # StrictInt: rechaza booleanos (true no se convierte en 1) y textos como "5".
    puntaje: StrictInt = Field(ge=1, le=5)
    comentario: str = Field(min_length=1)

    @field_validator("comentario")
    @classmethod
    def comentario_obligatorio_y_no_vacio(cls, value: str) -> str:
        """Rechaza comentarios vacíos o de solo espacios (RF-09)."""
        limpio = value.strip()
        if not limpio:
            raise ValueError("El comentario no puede estar vacío")
        return limpio


class ValoracionResponse(BaseModel):
    """Representación pública de una valoración."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    solicitud_id: int
    puntaje: int
    comentario: str | None
    fecha: datetime


class ValoracionConsultaResponse(BaseModel):
    """Ítem de GET /perfiles/{perfil_id}/valoraciones (RF-05).

    Solo expone puntaje, comentario y fecha (Roadmap 6.3): sin identificadores
    de valoración ni de solicitud, para no revelar datos internos.
    """

    model_config = ConfigDict(from_attributes=True)

    puntaje: int
    comentario: str | None
    fecha: datetime
