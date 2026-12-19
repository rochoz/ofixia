"""Pydantic schemas for professional profiles (RF-03, tasks 3.12 and 4.5)."""

from pydantic import (
    BaseModel,
    ConfigDict,
    ValidationInfo,
    field_validator,
    model_validator,
)


def _clean_text(value: str) -> str:
    """Trim surrounding whitespace so blank-only values are rejected."""
    return value.strip()


class PerfilProfesionalCreate(BaseModel):
    """Body for POST /perfiles; ownership is resolved from authentication."""

    model_config = ConfigDict(extra="forbid")

    nombre: str
    presentacion: str | None = None
    localidad: str | None = None
    telefono: str | None = None


class PerfilProfesionalUpdate(BaseModel):
    """Body of PATCH /perfiles/{perfil_id}: partial edit of the own profile.

    All fields are optional: omitted fields keep their value. ``usuario_id``,
    ``id`` and any other attribute are rejected by ``extra="forbid"``, so
    ownership and account state can never be modified from the body.
    """

    model_config = ConfigDict(extra="forbid")

    nombre: str | None = None
    presentacion: str | None = None
    localidad: str | None = None
    telefono: str | None = None

    @field_validator("nombre")
    @classmethod
    def nombre_not_blank(cls, value: str | None) -> str | None:
        """Reject an empty or whitespace-only name; explicit null is rejected below."""
        if value is None:
            return None
        cleaned = _clean_text(value)
        if not cleaned:
            raise ValueError("El nombre no puede estar vacío ni contener solo espacios")
        return cleaned

    @field_validator("presentacion", "localidad", "telefono")
    @classmethod
    def optional_text_not_blank(
        cls, value: str | None, info: ValidationInfo
    ) -> str | None:
        """Allow null to clear the column but reject whitespace-only strings."""
        if value is None:
            return None
        cleaned = _clean_text(value)
        if not cleaned:
            raise ValueError(
                f"El campo {info.field_name} no puede contener solo espacios"
            )
        return cleaned

    @model_validator(mode="after")
    def at_least_one_field(self) -> "PerfilProfesionalUpdate":
        """A PATCH body must include at least one allowed field."""
        if "nombre" in self.model_fields_set and self.nombre is None:
            raise ValueError("El nombre no puede ser null")
        if not self.model_fields_set:
            raise ValueError("Debe indicar al menos un campo a modificar")
        return self


class PerfilProfesionalResponse(BaseModel):
    """Public response for a professional profile."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    presentacion: str | None
    localidad: str | None
    telefono: str | None
