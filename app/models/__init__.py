"""Application SQLAlchemy models.

Importing this package registers all model tables in ``Base.metadata`` for
Alembic.
"""

from app.models.categoria import Categoria
from app.models.perfil_profesional import PerfilProfesional
from app.models.servicio import Servicio
from app.models.solicitud import Solicitud
from app.models.usuario import Usuario
from app.models.valoracion import Valoracion

__all__ = [
    "Categoria",
    "PerfilProfesional",
    "Servicio",
    "Solicitud",
    "Usuario",
    "Valoracion",
]
