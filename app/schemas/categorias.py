"""Pydantic schemas for the Category module (RF-02)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def clean_nombre(value: str) -> str:
    """Trim surrounding whitespace so uniqueness does not depend on padding."""
    return value.strip()


class CategoriaCreate(BaseModel):
    """Body of POST /categorias: only the name; the server sets activa=true."""

    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(min_length=1)

    @field_validator("nombre")
    @classmethod
    def nombre_not_blank(cls, value: str) -> str:
        """Reject names that are empty or contain only whitespace."""
        cleaned = clean_nombre(value)
        if not cleaned:
            raise ValueError("El nombre no puede estar vacío ni contener solo espacios")
        return cleaned


class CategoriaUpdate(BaseModel):
    """Body of PATCH /categorias/{id}: rename and/or deactivate (never reactivate)."""

    model_config = ConfigDict(extra="forbid")

    nombre: str | None = Field(default=None, min_length=1)
    activa: Literal[False] | None = None

    @field_validator("nombre")
    @classmethod
    def nombre_not_blank(cls, value: str | None) -> str | None:
        """Reject names that are empty or contain only whitespace."""
        if value is None:
            return None
        cleaned = clean_nombre(value)
        if not cleaned:
            raise ValueError("El nombre no puede estar vacío ni contener solo espacios")
        return cleaned

    @model_validator(mode="after")
    def at_least_one_field(self) -> "CategoriaUpdate":
        """A PATCH body must change something and must not use explicit nulls."""
        if "nombre" in self.model_fields_set and self.nombre is None:
            raise ValueError("El nombre no puede ser null")
        if "activa" in self.model_fields_set and self.activa is None:
            raise ValueError("El campo activa no puede ser null")
        if self.nombre is None and self.activa is None:
            raise ValueError("Debe indicar al menos un campo a modificar")
        return self


class CategoriaResponse(BaseModel):
    """Public representation of a category."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    activa: bool
