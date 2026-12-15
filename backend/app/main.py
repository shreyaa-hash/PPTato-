"""FastAPI application entrypoint for PPTato."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pymongo.errors import PyMongoError

from app.api.router import api_router
from app.core.config import get_settings
from app.db.mongodb import mongodb_manager


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Initialize and cleanly tear down shared application resources."""
    settings = get_settings()
    await mongodb_manager.connect(settings)
    if mongodb_manager.is_initialized:
        try:
            await mongodb_manager.ensure_indexes()
        except PyMongoError:
            # Startup stays resilient if Atlas is temporarily unreachable.
            pass
    try:
        yield
    finally:
        await mongodb_manager.close()


def create_application() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition"],
    )

    application.include_router(api_router, prefix="/api")

    @application.get("/", tags=["Root"], summary="API root metadata")
    async def root() -> dict[str, str]:
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "health": "/api/health",
            "db_health": "/api/health/db",
            "docs": "/docs",
        }

    return application


app = create_application()
