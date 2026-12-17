"""Feature routers will be added here as requirements are defined."""

from fastapi import APIRouter

from app.routers.categorias import router as categorias_router
from app.routers.perfiles import router as perfiles_router
from app.routers.servicios import router as servicios_router
from app.routers.solicitudes import router as solicitudes_router

router = APIRouter()
router.include_router(categorias_router)
router.include_router(perfiles_router)
router.include_router(servicios_router)
router.include_router(solicitudes_router)
