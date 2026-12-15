"""Health-check and MongoDB Atlas connection verification endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse

from app.core.config import Settings, get_settings
from app.db.mongodb import mongodb_manager
from app.schemas.health import DatabaseHealthResponse, HealthResponse

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Backend service health check",
)
async def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return service availability and runtime metadata."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/health/db",
    response_model=DatabaseHealthResponse,
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": DatabaseHealthResponse,
            "description": "MongoDB Atlas is not configured or unreachable.",
        }
    },
    summary="Verify MongoDB Atlas connection",
)
async def verify_database_connection(
    settings: Settings = Depends(get_settings),
) -> DatabaseHealthResponse | JSONResponse:
    """Ping MongoDB Atlas and report connection status without exposing credentials."""
    configured = settings.is_mongodb_configured
    connected, latency_ms, message = await mongodb_manager.verify_connection(settings)

    if connected:
        db_status = "connected"
    elif not configured:
        db_status = "not_configured"
    else:
        db_status = "disconnected"

    payload = DatabaseHealthResponse(
        status=db_status,
        configured=configured,
        connected=connected,
        database=settings.mongodb_db_name,
        latency_ms=latency_ms,
        message=message,
        timestamp=datetime.now(timezone.utc),
    )

    if not connected:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(mode="json"),
        )

    return payload
