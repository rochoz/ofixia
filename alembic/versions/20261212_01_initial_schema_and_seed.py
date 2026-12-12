"""Create the initial Ofixia schema and seed admin/categories.

The administrator credentials are supplied at migration time through
``ADMIN_EMAIL`` and ``ADMIN_PASSWORD_HASH``. The latter must already be a
bcrypt hash; plaintext passwords are never read or stored by this revision.
"""

from __future__ import annotations

import os
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261212_01"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all six tables and insert the initial administrator/categories."""
    admin_email = os.environ.get("ADMIN_EMAIL", "").strip()
    admin_password_hash = os.environ.get("ADMIN_PASSWORD_HASH", "").strip()
    if not admin_email or not admin_password_hash:
        raise RuntimeError(
            "ADMIN_EMAIL and ADMIN_PASSWORD_HASH must be set before applying "
            "the initial migration; ADMIN_PASSWORD_HASH must be a bcrypt hash."
        )
    if (
        len(admin_password_hash) != 60
        or not admin_password_hash.startswith(("$2a$", "$2b$", "$2y$"))
    ):
        raise RuntimeError("ADMIN_PASSWORD_HASH is not in bcrypt hash format.")

    bind = op.get_bind()

    op.create_table(
        "usuarios",
        sa.Column("id_usuario", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("password_hash", sa.String(), nullable=False),
        sa.Column("rol", sa.String(), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id_usuario"),
        sa.UniqueConstraint("email"),
    )
    op.create_table(
        "categorias",
        sa.Column("id_categoria", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("activa", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id_categoria"),
        sa.UniqueConstraint("nombre"),
    )
    op.create_table(
        "perfiles_profesionales",
        sa.Column("id_perfil", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("presentacion", sa.String(), nullable=True),
        sa.Column("localidad", sa.String(), nullable=True),
        sa.Column("telefono", sa.String(), nullable=True),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id_usuario"]),
        sa.PrimaryKeyConstraint("id_perfil"),
        sa.UniqueConstraint("usuario_id"),
    )
    op.create_table(
        "servicios",
        sa.Column("id_servicio", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("perfil_id", sa.Integer(), nullable=False),
        sa.Column("categoria_id", sa.Integer(), nullable=False),
        sa.Column("titulo", sa.String(), nullable=False),
        sa.Column("descripcion", sa.String(), nullable=False),
        sa.Column("condiciones", sa.String(), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["categoria_id"], ["categorias.id_categoria"]),
        sa.ForeignKeyConstraint(["perfil_id"], ["perfiles_profesionales.id_perfil"]),
        sa.PrimaryKeyConstraint("id_servicio"),
    )
    op.create_table(
        "solicitudes",
        sa.Column("id_solicitud", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("cliente_id", sa.Integer(), nullable=False),
        sa.Column("servicio_id", sa.Integer(), nullable=False),
        sa.Column("mensaje", sa.String(), nullable=False),
        sa.Column("monto_presupuesto", sa.Numeric(12, 2), nullable=True),
        sa.Column("fecha_reunion", sa.DateTime(timezone=True), nullable=True),
        sa.Column("estado", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(["cliente_id"], ["usuarios.id_usuario"]),
        sa.ForeignKeyConstraint(["servicio_id"], ["servicios.id_servicio"]),
        sa.PrimaryKeyConstraint("id_solicitud"),
    )
    op.create_table(
        "valoraciones",
        sa.Column("id_valoracion", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("solicitud_id", sa.Integer(), nullable=False),
        sa.Column("puntaje", sa.Integer(), nullable=False),
        sa.Column("comentario", sa.String(), nullable=True),
        sa.Column("fecha", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "puntaje >= 1 AND puntaje <= 5",
            name="ck_valoraciones_puntaje_rango",
        ),
        sa.ForeignKeyConstraint(["solicitud_id"], ["solicitudes.id_solicitud"]),
        sa.PrimaryKeyConstraint("id_valoracion"),
        sa.UniqueConstraint("solicitud_id"),
    )

    bind.execute(
        sa.insert(sa.table(
            "usuarios",
            sa.column("email", sa.String()),
            sa.column("password_hash", sa.String()),
            sa.column("rol", sa.String()),
            sa.column("activo", sa.Boolean()),
        )).values(
            email=admin_email,
            password_hash=admin_password_hash,
            rol="administrador",
            activo=True,
        )
    )

    category_table = sa.table(
        "categorias",
        sa.column("nombre", sa.String()),
        sa.column("activa", sa.Boolean()),
    )
    bind.execute(
        sa.insert(category_table),
        [
            {"nombre": "Electricidad", "activa": True},
            {"nombre": "Plomería", "activa": True},
            {"nombre": "Carpintería", "activa": True},
            {"nombre": "Pintura", "activa": True},
        ],
    )


def downgrade() -> None:
    """Drop the schema in reverse dependency order, including its seed rows."""
    op.drop_table("valoraciones")
    op.drop_table("solicitudes")
    op.drop_table("servicios")
    op.drop_table("perfiles_profesionales")
    op.drop_table("categorias")
    op.drop_table("usuarios")
