"""Top-level API router aggregating modular route groups."""

from fastapi import APIRouter

from app.api.routes.ai import router as ai_router
from app.api.routes.assistant import router as assistant_router
from app.api.routes.auth import router as auth_router
from app.api.routes.deliverables import router as deliverables_router
from app.api.routes.documents import router as documents_router
from app.api.routes.health import router as health_router
from app.api.routes.presentations import router as presentations_router
from app.api.routes.projects import router as projects_router
from app.api.routes.product import router as product_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(projects_router)
api_router.include_router(documents_router)
api_router.include_router(presentations_router)
api_router.include_router(assistant_router)
api_router.include_router(deliverables_router)
api_router.include_router(ai_router)
api_router.include_router(product_router)
