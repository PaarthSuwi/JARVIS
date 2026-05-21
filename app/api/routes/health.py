"""Health check endpoint."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    version: str
    model: str
    timestamp: str


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Returns system health status."""
    settings = get_settings()
    return HealthResponse(
        status="ok",
        version=settings.app_version,
        model=settings.model_name,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/")
async def root() -> dict:
    """Root endpoint — welcome message."""
    settings = get_settings()
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "docs": "/docs",
    }
