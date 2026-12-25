"""
JARVIS FastAPI Application Factory
------------------------------------
Creates and configures the FastAPI app instance.
Import `create_app()` in main.py.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.middleware import RequestLoggingMiddleware
from app.api.routes import chat, health, memory, tools
from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.memory.database import init_db_sync

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Startup and shutdown lifecycle."""
    settings = get_settings()

    # Startup
    logger.info(f"[JARVIS] Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"[JARVIS] Model: {settings.model_provider}/{settings.model_name}")
    logger.info(f"[JARVIS] DB: {settings.db_path_resolved}")

    # Initialise database schema
    init_db_sync()

    # Pre-warm tool registry and memory (these are always safe)
    from app.tools.registry import get_tool_registry
    from app.memory.service import get_memory_service

    get_tool_registry()
    get_memory_service()

    # LLM provider is initialised lazily on first request
    # (avoids startup failures when API key or network is unavailable)
    logger.info("[JARVIS] Ready to serve requests.")
    yield

    # Shutdown
    logger.info("[JARVIS] Shutting down.")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    # Setup logging first
    setup_logging(
        level=settings.log_level,
        log_file=settings.log_file,
        app_name=settings.app_name,
    )

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "JARVIS — Intelligent AI Assistant. "
            "Conversational AI with tool execution and persistent memory."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # ── Middleware ─────────────────────────────────────────────
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Routes ─────────────────────────────────────────────────
    app.include_router(health.router)
    app.include_router(chat.router)
    app.include_router(memory.router)
    app.include_router(tools.router)

    return app


app = create_app()
