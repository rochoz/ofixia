"""Category persistence model."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.servicio import Servicio


class Categoria(Base):
    """Category and its related services."""

    __tablename__ = "categorias"

    id: Mapped[int] = mapped_column(
        "id_categoria",
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    nombre: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    activa: Mapped[bool] = mapped_column(Boolean, nullable=False)

    servicios: Mapped[list[Servicio]] = relationship(
        "Servicio",
        back_populates="categoria",
    )
