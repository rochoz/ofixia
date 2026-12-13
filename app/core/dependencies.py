"""FastAPI dependencies for authentication and role authorization."""

from collections.abc import Callable
from typing import Annotated, Protocol

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db.session import get_db


class AuthenticatedUser(Protocol):
    """Shape returned by get_current_user.

    The real SQLAlchemy Usuario model satisfies this shape. A Protocol is used
    while the model is not merged, so this module does not import it yet.
    """

    id: int
    email: str
    rol: str
    activo: bool


# auto_error=False lets us answer 401 (instead of FastAPI 0.115's default 403)
# when the Authorization header is missing.
bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> AuthenticatedUser:
    """Return the user identified by the bearer token.

    STUB: real JWT validation arrives in task 4.1. Until then every call is
    rejected with 401 so protected routes are never open by accident.
    Tests replace this dependency through app.dependency_overrides.
    """
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido o vencido",
        headers={"WWW-Authenticate": "Bearer"},
    )


def require_role(*allowed_roles: str) -> Callable[..., AuthenticatedUser]:
    """Build a dependency that only allows active users with the given roles."""
    if not allowed_roles:
        raise ValueError("require_role requiere al menos un rol permitido")

    def check_role(
        current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    ) -> AuthenticatedUser:
        """Reject inactive users with 401 and unauthorized roles with 403."""
        if not current_user.activo:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido o vencido",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if current_user.rol not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tenés permisos para esta acción",
            )
        return current_user

    return check_role


def ensure_owner(
    current_user: AuthenticatedUser,
    owner_id: int,
) -> None:
    """Verify that the authenticated user owns the target resource.

    STUB: ownership enforcement is not implemented yet. Per
    docs/contratos-seguridad.md, resources owned by another user return 404
    when their existence must be hidden, and 403 when the authenticated user
    lacks the required role or permission without hiding existence. This stub
    performs no database queries and must not be treated as an active security
    control.
    """
    raise NotImplementedError(
        "ensure_owner is a contract stub pending functional implementation."
    )
