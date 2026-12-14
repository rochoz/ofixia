"""FastAPI application entry point."""

from fastapi import FastAPI

from app.core.config import settings
from app.routers import router
from app.routers.auth import router as auth_router

app = FastAPI(title=settings.project_name, description=settings.project_description)
app.include_router(router)
app.include_router(auth_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Return a lightweight service health status."""
    return {"status": "ok"}
