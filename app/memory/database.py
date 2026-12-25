"""
SQLite Database Initialisation
--------------------------------
Creates and manages the SQLite connection.  Uses aiosqlite for async I/O.
All schema migrations are handled here.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

import aiosqlite

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
_wal_configured_paths: set[str] = set()

def get_db_path() -> str:
    return str(get_settings().db_path_resolved)


# ── Schema ────────────────────────────────────────────────────
SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id          TEXT PRIMARY KEY,
    title       TEXT,
    metadata    TEXT DEFAULT '{}',
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id              TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    role            TEXT NOT NULL,
    content         TEXT NOT NULL,
    metadata        TEXT DEFAULT '{}',
    created_at      TEXT NOT NULL,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS preferences (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_messages_conv
    ON messages(conversation_id, created_at);
"""


def init_db_sync(db_path: Optional[str] = None) -> None:
    """Synchronous schema init — safe to call at startup."""
    path = db_path or get_db_path()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=30.0)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript(SCHEMA)
        conn.commit()
        _wal_configured_paths.add(path)
        logger.info(f"SQLite database initialised at {path}")
    finally:
        conn.close()


async def get_db() -> aiosqlite.Connection:
    """Open and return an async SQLite connection (caller must close)."""
    path = get_db_path()
    db = await aiosqlite.connect(path, timeout=30.0)
    db.row_factory = aiosqlite.Row
    if path not in _wal_configured_paths:
        await db.execute("PRAGMA journal_mode=WAL")
        _wal_configured_paths.add(path)
    await db.execute("PRAGMA foreign_keys=ON")
    return db
