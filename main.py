"""
JARVIS — Main Entry Point
--------------------------
Supports two modes:
  python main.py             → Start the FastAPI server (default)
  python main.py --mode api  → Start the FastAPI server
  python main.py --mode terminal → Start the terminal interface

Usage:
  python main.py
  python main.py --mode terminal
  python main.py --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import argparse
import sys


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="JARVIS — Intelligent AI Assistant",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--mode",
        choices=["api", "terminal"],
        default="api",
        help="Run mode: 'api' starts the FastAPI server, 'terminal' starts the CLI.",
    )
    parser.add_argument("--host", default=None, help="API server host (overrides .env)")
    parser.add_argument("--port", type=int, default=None, help="API server port (overrides .env)")
    parser.add_argument("--reload", action="store_true", help="Enable hot-reload (dev mode)")
    return parser.parse_args()


def run_api(host: str | None = None, port: int | None = None, reload: bool = False) -> None:
    """Launch the FastAPI server with Uvicorn."""
    import sys
    import uvicorn
    from app.core.config import get_settings

    settings = get_settings()
    _host = host or settings.host
    _port = port or settings.port

    # Windows consoles default to cp1252 and crash on emoji; fall back to ASCII there.
    robot = "\U0001f916" if (sys.stdout.encoding or "").lower().startswith("utf") else "[JARVIS]"
    print(f"\n{robot} JARVIS API starting on http://{_host}:{_port}")
    print(f"   Docs: http://{_host}:{_port}/docs")
    print(f"   Model: {settings.model_provider}/{settings.model_name}\n")

    uvicorn.run(
        "app.api.app:create_app",
        host=_host,
        port=_port,
        reload=reload,
        factory=True,
        log_level=settings.log_level.lower(),
    )


def run_terminal() -> None:
    """Launch the interactive terminal interface."""
    from app.ui.terminal import run_terminal as _run_terminal
    _run_terminal()


def main() -> None:
    args = parse_args()

    if args.mode == "terminal":
        run_terminal()
    else:
        run_api(host=args.host, port=args.port, reload=args.reload)


if __name__ == "__main__":
    main()
