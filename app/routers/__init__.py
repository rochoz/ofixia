"""Feature routers will be added here as requirements are defined."""

from fastapi import APIRouter

from app.routers.solicitudes import router as solicitudes_router

router = APIRouter()
router.include_router(solicitudes_router)
