"""Professional profile persistence model."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.servicio import Servicio
    from app.models.usuario import Usuario


class PerfilProfesional(Base):
    """Profile associated with one user and its services."""

    __tablename__ = "perfiles_profesionales"

    id: Mapped[int] = mapped_column(
        "id_perfil",
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    usuario_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("usuarios.id_usuario"),
        unique=True,
        nullable=False,
    )
    nombre: Mapped[str] = mapped_column(String, nullable=False)
    presentacion: Mapped[str | None] = mapped_column(String, nullable=True)
    localidad: Mapped[str | None] = mapped_column(String, nullable=True)
    telefono: Mapped[str | None] = mapped_column(String, nullable=True)

    usuario: Mapped[Usuario] = relationship(
        "Usuario",
        back_populates="perfil_profesional",
    )
    servicios: Mapped[list[Servicio]] = relationship(
        "Servicio",
        back_populates="perfil",
    )
