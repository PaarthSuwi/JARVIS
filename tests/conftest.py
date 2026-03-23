"""
Pytest configuration and shared fixtures.
"""

import os
import asyncio
import tempfile
from pathlib import Path
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport

# Ensure no proxy env vars interfere with httpx in tests
for _var in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
    os.environ.pop(_var, None)

# ── Set test environment BEFORE importing app ──────────────────
os.environ.setdefault("MODEL_PROVIDER", "openai")
os.environ.setdefault("API_KEY", "test-key-not-used")
os.environ.setdefault("MODEL_NAME", "gpt-4o-mini")
os.environ.setdefault("ENABLE_VOICE", "false")
os.environ.setdefault("ENABLE_SHELL_TOOL", "false")
os.environ.setdefault("DEBUG", "true")
os.environ.setdefault("LOG_LEVEL", "DEBUG")


@pytest.fixture(scope="session")
def temp_workspace(tmp_path_factory) -> Path:
    """Temporary workspace directory for tests."""
    workspace = tmp_path_factory.mktemp("workspace")
    os.environ["WORKSPACE_ROOT"] = str(workspace)
    return workspace


@pytest.fixture(scope="session")
def temp_db(tmp_path_factory) -> Path:
    """Temporary SQLite database for tests."""
    db_dir = tmp_path_factory.mktemp("db")
    db_path = db_dir / "test_jarvis.db"
    os.environ["DB_PATH"] = str(db_path)
    return db_path


@pytest.fixture(scope="session", autouse=True)
def setup_test_env(temp_workspace, temp_db):
    """Apply test environment before any imports."""
    os.environ["WORKSPACE_ROOT"] = str(temp_workspace)
    os.environ["DB_PATH"] = str(temp_db)
    os.environ["LOG_FILE"] = str(temp_db.parent / "test.log")
    yield


@pytest.fixture
def app(setup_test_env):
    """Create a fresh FastAPI test app."""
    # Clear caches to pick up test environment
    import importlib
    from app.core import config as config_module
    config_module.get_settings.cache_clear()

    from app.api.app import create_app
    from app.memory.database import init_db_sync
    init_db_sync()
    return create_app()


@pytest.fixture
def client(app):
    """Synchronous test client."""
    with TestClient(app) as c:
        yield c


@pytest_asyncio.fixture
async def async_client(app) -> AsyncGenerator[AsyncClient, None]:
    """Async test client."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
