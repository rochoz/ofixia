"""Service request persistence model."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.servicio import Servicio
    from app.models.usuario import Usuario
    from app.models.valoracion import Valoracion


class Solicitud(Base):
    """Request linking a client to a service."""

    __tablename__ = "solicitudes"

    id: Mapped[int] = mapped_column(
        "id_solicitud",
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    cliente_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("usuarios.id_usuario"),
        nullable=False,
    )
    servicio_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("servicios.id_servicio"),
        nullable=False,
    )
    mensaje: Mapped[str] = mapped_column(String, nullable=False)
    monto_presupuesto: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )
    fecha_reunion: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    estado: Mapped[str] = mapped_column(String, nullable=False)

    cliente: Mapped[Usuario] = relationship(
        "Usuario",
        back_populates="solicitudes",
    )
    servicio: Mapped[Servicio] = relationship(
        "Servicio",
        back_populates="solicitudes",
    )
    valoracion: Mapped[Valoracion | None] = relationship(
        "Valoracion",
        back_populates="solicitud",
        uselist=False,
    )
