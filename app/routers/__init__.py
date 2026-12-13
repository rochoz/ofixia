"""Feature routers will be added here as requirements are defined."""

from fastapi import APIRouter

from app.routers.categorias import router as categorias_router

router = APIRouter()
router.include_router(categorias_router)
