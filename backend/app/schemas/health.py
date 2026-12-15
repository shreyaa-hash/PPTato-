"""Health check and database verification response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response schema for the backend health-check endpoint."""

    status: Literal["ok"]
    service: str
    version: str
    environment: str
    timestamp: datetime


class DatabaseHealthResponse(BaseModel):
    """Response schema for the MongoDB Atlas verification endpoint."""

    status: Literal["connected", "not_configured", "disconnected"]
    configured: bool
    connected: bool
    database: str
    latency_ms: float | None = None
    message: str
    timestamp: datetime
