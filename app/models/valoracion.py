"""Rating persistence model."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.solicitud import Solicitud


class Valoracion(Base):
    """One rating associated with a service request."""

    __tablename__ = "valoraciones"
    __table_args__ = (
        CheckConstraint(
            "puntaje >= 1 AND puntaje <= 5",
            name="ck_valoraciones_puntaje_rango",
        ),
    )

    id: Mapped[int] = mapped_column(
        "id_valoracion",
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    solicitud_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("solicitudes.id_solicitud"),
        unique=True,
        nullable=False,
    )
    puntaje: Mapped[int] = mapped_column(Integer, nullable=False)
    comentario: Mapped[str | None] = mapped_column(String, nullable=True)
    fecha: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    solicitud: Mapped[Solicitud] = relationship(
        "Solicitud",
        back_populates="valoracion",
    )
