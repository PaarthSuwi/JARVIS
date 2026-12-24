"""Health check endpoint."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    version: str
    provider: str
    model: str
    timestamp: str


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Returns system health status."""
    settings = get_settings()
    from app.llm.providers import get_llm_provider

    llm = get_llm_provider()
    return HealthResponse(
        status="ok",
        version=settings.app_version,
        provider=settings.model_provider,
        model=llm.model_name,
        timestamp=datetime.utcnow().isoformat(),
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
