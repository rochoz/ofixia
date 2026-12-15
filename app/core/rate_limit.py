"""Rate limiting para los endpoints de autenticacion."""

from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

# El almacenamiento por defecto es en memoria: el limite se aplica por proceso.
limiter = Limiter(key_func=get_remote_address)


def rate_limit_exceeded_handler(
    request: Request,
    exc: RateLimitExceeded,
) -> JSONResponse:
    """Devuelve 429 con el mismo formato de error que el resto de la API."""
    return JSONResponse(
        status_code=429,
        content={"detail": "Demasiados intentos. Probá de nuevo más tarde"},
    )
