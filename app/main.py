"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.core.rate_limit import limiter, rate_limit_exceeded_handler
from app.core.validation_errors import handle_request_validation_error
from app.routers import router
from app.routers.auth import router as auth_router

app = FastAPI(title=settings.project_name, description=settings.project_description)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
app.add_exception_handler(RequestValidationError, handle_request_validation_error)
app.include_router(router)
app.include_router(auth_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Return a lightweight service health status."""
    return {"status": "ok"}
