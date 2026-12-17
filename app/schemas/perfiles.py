"""Pydantic schemas for professional profiles (RF-03, task 3.12)."""

from pydantic import BaseModel, ConfigDict


class PerfilProfesionalCreate(BaseModel):
    """Body for POST /perfiles; ownership is resolved from authentication."""

    model_config = ConfigDict(extra="forbid")

    nombre: str
    presentacion: str | None = None
    localidad: str | None = None
    telefono: str | None = None


class PerfilProfesionalResponse(BaseModel):
    """Public response for a professional profile."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    presentacion: str | None
    localidad: str | None
    telefono: str | None
