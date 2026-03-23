"""
FastAPI Middleware
------------------
Request logging, timing, and error handling middleware.
"""

from __future__ import annotations

import time
import uuid

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.logging import get_logger

logger = get_logger("jarvis.api")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Logs every request with timing and status code."""

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = str(uuid.uuid4())[:8]
        start = time.perf_counter()

        logger.info(
            f"[{request_id}] → {request.method} {request.url.path}"
        )

        try:
            response = await call_next(request)
        except Exception as exc:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error(
                f"[{request_id}] ✗ Unhandled exception: {exc} ({elapsed:.1f}ms)"
            )
            raise

        elapsed = (time.perf_counter() - start) * 1000
        logger.info(
            f"[{request_id}] ← {response.status_code} ({elapsed:.1f}ms)"
        )
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = f"{elapsed:.1f}ms"
        return response
