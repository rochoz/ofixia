"""Usuario persistence model."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.perfil_profesional import PerfilProfesional
    from app.models.solicitud import Solicitud


class Usuario(Base):
    """Account identity and its structural relationships."""

    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(
        "id_usuario",
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    # These attributes remain nullable until their requiredness is agreed.
    email: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    rol: Mapped[str] = mapped_column(String, nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False)

    perfil_profesional: Mapped[PerfilProfesional | None] = relationship(
        "PerfilProfesional",
        back_populates="usuario",
        uselist=False,
    )
    solicitudes: Mapped[list[Solicitud]] = relationship(
        "Solicitud",
        back_populates="cliente",
    )
