"""
JARVIS Structured Logging
--------------------------
Configures structured logging with both console and file handlers.
Provides a get_logger() factory used throughout the application.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Optional


_INITIALIZED = False


def setup_logging(
    level: str = "INFO",
    log_file: Optional[str] = None,
    app_name: str = "JARVIS",
) -> None:
    """Configure root logger for the entire application.

    Call once at startup. Subsequent calls are no-ops.
    """
    global _INITIALIZED
    if _INITIALIZED:
        return
    _INITIALIZED = True

    numeric_level = getattr(logging, level.upper(), logging.INFO)

    # ── Formatter ─────────────────────────────────────────────
    fmt = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"
    formatter = logging.Formatter(fmt=fmt, datefmt=datefmt)

    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    # Remove default handlers
    root_logger.handlers.clear()

    # ── Console handler ───────────────────────────────────────
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(numeric_level)
    root_logger.addHandler(console_handler)

    # ── File handler ──────────────────────────────────────────
    if log_file:
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        file_handler.setLevel(numeric_level)
        root_logger.addHandler(file_handler)

    # Silence noisy libraries
    for noisy in ("httpx", "httpcore", "openai", "urllib3", "asyncio"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    root_logger.info(f"[{app_name}] Logging initialized — level={level}")


def get_logger(name: str) -> logging.Logger:
    """Return a named logger.  Call after setup_logging() has run."""
    return logging.getLogger(name)
