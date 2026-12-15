"""Pydantic schemas for the Service module (RF-04, task 3.10)."""

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _clean_text(value: str) -> str:
    """Trim surrounding whitespace so blank-only values are rejected."""
    return value.strip()


class ServicioCreate(BaseModel):
    """Body of POST /servicios: publish a service on the caller's own profile.

    The profile is never taken from the body: the router resolves it from the
    authenticated user. ``activo`` is always set to true by the server.
    """

    model_config = ConfigDict(extra="forbid")

    titulo: str = Field(min_length=1)
    descripcion: str = Field(min_length=1)
    condiciones: str | None = Field(default=None)
    categoria_id: int = Field(gt=0)

    @field_validator("titulo", "descripcion")
    @classmethod
    def text_not_blank(cls, value: str) -> str:
        """Reject titles and descriptions that are empty or only whitespace."""
        cleaned = _clean_text(value)
        if not cleaned:
            raise ValueError("El campo no puede estar vacío ni contener solo espacios")
        return cleaned

    @field_validator("condiciones")
    @classmethod
    def condiciones_not_blank(cls, value: str | None) -> str | None:
        """Allow null condiciones but reject whitespace-only strings."""
        if value is None:
            return None
        cleaned = _clean_text(value)
        if not cleaned:
            raise ValueError("Las condiciones no pueden contener solo espacios")
        return cleaned


class ServicioUpdate(BaseModel):
    """Body of PATCH /servicios/{id}: partial edit of an owned service.

    ``activo`` is intentionally absent: deactivation belongs to task 4.4.
    """

    model_config = ConfigDict(extra="forbid")

    titulo: str | None = Field(default=None, min_length=1)
    descripcion: str | None = Field(default=None, min_length=1)
    condiciones: str | None = None
    categoria_id: int | None = Field(default=None, gt=0)

    @field_validator("titulo", "descripcion")
    @classmethod
    def text_not_blank(cls, value: str | None) -> str | None:
        """Reject titles and descriptions that are empty or only whitespace."""
        if value is None:
            return None
        cleaned = _clean_text(value)
        if not cleaned:
            raise ValueError("El campo no puede estar vacío ni contener solo espacios")
        return cleaned

    @field_validator("condiciones")
    @classmethod
    def condiciones_not_blank(cls, value: str | None) -> str | None:
        """Reject whitespace-only strings; explicit null is rejected below."""
        if value is None:
            return None
        cleaned = _clean_text(value)
        if not cleaned:
            raise ValueError("Las condiciones no pueden contener solo espacios")
        return cleaned

    @model_validator(mode="after")
    def at_least_one_field(self) -> "ServicioUpdate":
        """A PATCH body must change something and must not use explicit nulls."""
        if "titulo" in self.model_fields_set and self.titulo is None:
            raise ValueError("El título no puede ser null")
        if "descripcion" in self.model_fields_set and self.descripcion is None:
            raise ValueError("La descripción no puede ser null")
        if "condiciones" in self.model_fields_set and self.condiciones is None:
            raise ValueError("El campo condiciones no puede ser null")
        if "categoria_id" in self.model_fields_set and self.categoria_id is None:
            raise ValueError("El campo categoria_id no puede ser null")
        if (
            self.titulo is None
            and self.descripcion is None
            and self.condiciones is None
            and self.categoria_id is None
        ):
            raise ValueError("Debe indicar al menos un campo a modificar")
        return self


class ServicioResponse(BaseModel):
    """Public representation of a service owned by a professional profile."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    categoria_id: int
    titulo: str
    descripcion: str
    condiciones: str | None
    activo: bool
