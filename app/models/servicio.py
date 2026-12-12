"""Service persistence model."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.categoria import Categoria
    from app.models.perfil_profesional import PerfilProfesional
    from app.models.solicitud import Solicitud


class Servicio(Base):
    """Service offered by a professional profile in one category."""

    __tablename__ = "servicios"

    id: Mapped[int] = mapped_column(
        "id_servicio",
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    perfil_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("perfiles_profesionales.id_perfil"),
        nullable=False,
    )
    categoria_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("categorias.id_categoria"),
        nullable=False,
    )
    titulo: Mapped[str] = mapped_column(String, nullable=False)
    descripcion: Mapped[str] = mapped_column(String, nullable=False)
    condiciones: Mapped[str | None] = mapped_column(String, nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False)

    perfil: Mapped[PerfilProfesional] = relationship(
        "PerfilProfesional",
        back_populates="servicios",
    )
    categoria: Mapped[Categoria] = relationship(
        "Categoria",
        back_populates="servicios",
    )
    solicitudes: Mapped[list[Solicitud]] = relationship(
        "Solicitud",
        back_populates="servicio",
    )
