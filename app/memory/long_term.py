"""
Long-Term Memory — SQLite Persistence Layer
---------------------------------------------
Stores all conversations, messages, and user preferences.
Provides retrieval methods for past conversations.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

from app.core.exceptions import ConversationNotFoundError
from app.core.logging import get_logger
from app.memory.database import get_db

logger = get_logger(__name__)


def _now() -> str:
    return datetime.utcnow().isoformat()


class LongTermMemory:
    """Async SQLite-backed persistent memory."""

    # ── Conversations ─────────────────────────────────────────

    async def create_conversation(
        self,
        title: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        conversation_id: Optional[str] = None,
    ) -> str:
        """Create a new conversation record. Returns the ID."""
        cid = conversation_id or str(uuid4())
        now = _now()
        db = await get_db()
        try:
            await db.execute(
                "INSERT INTO conversations (id, title, metadata, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (cid, title, json.dumps(metadata or {}), now, now),
            )
            await db.commit()
        finally:
            await db.close()
        logger.debug(f"[LTM] Created conversation id={cid}")
        return cid

    async def get_conversation(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Fetch conversation metadata (no messages)."""
        db = await get_db()
        try:
            async with db.execute(
                "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
            ) as cursor:
                row = await cursor.fetchone()
        finally:
            await db.close()
        if not row:
            return None
        return dict(row)

    async def list_conversations(
        self, limit: int = 50, offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Return recent conversations ordered by updated_at desc."""
        db = await get_db()
        try:
            async with db.execute(
                "SELECT id, title, created_at, updated_at FROM conversations "
                "ORDER BY updated_at DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ) as cursor:
                rows = await cursor.fetchall()
        finally:
            await db.close()
        return [dict(r) for r in rows]

    async def update_conversation_title(
        self, conversation_id: str, title: str
    ) -> None:
        db = await get_db()
        try:
            await db.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                (title, _now(), conversation_id),
            )
            await db.commit()
        finally:
            await db.close()

    async def delete_conversation(self, conversation_id: str) -> bool:
        db = await get_db()
        try:
            cursor = await db.execute(
                "DELETE FROM conversations WHERE id = ?", (conversation_id,)
            )
            await db.commit()
            return (cursor.rowcount or 0) > 0
        finally:
            await db.close()

    # ── Messages ──────────────────────────────────────────────

    async def save_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
        message_id: Optional[str] = None,
    ) -> str:
        """Persist a message and touch the conversation updated_at."""
        mid = message_id or str(uuid4())
        now = _now()
        db = await get_db()
        try:
            await db.execute(
                "INSERT INTO messages (id, conversation_id, role, content, metadata, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (mid, conversation_id, role, content, json.dumps(metadata or {}), now),
            )
            await db.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id),
            )
            await db.commit()
        finally:
            await db.close()
        return mid

    async def get_messages(
        self,
        conversation_id: str,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """Return messages for a conversation ordered by created_at asc."""
        query = (
            "SELECT * FROM messages WHERE conversation_id = ? "
            "ORDER BY created_at ASC"
        )
        params: List[Any] = [conversation_id]
        if limit:
            query += " LIMIT ? OFFSET ?"
            params += [limit, offset]

        db = await get_db()
        try:
            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
        finally:
            await db.close()
        return [dict(r) for r in rows]

    async def get_message_count(self, conversation_id: str) -> int:
        db = await get_db()
        try:
            async with db.execute(
                "SELECT COUNT(*) as cnt FROM messages WHERE conversation_id = ?",
                (conversation_id,),
            ) as cursor:
                row = await cursor.fetchone()
        finally:
            await db.close()
        return row["cnt"] if row else 0

    # ── Preferences ───────────────────────────────────────────

    async def set_preference(self, key: str, value: Any) -> None:
        now = _now()
        db = await get_db()
        try:
            await db.execute(
                "INSERT INTO preferences (key, value, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at",
                (key, json.dumps(value), now),
            )
            await db.commit()
        finally:
            await db.close()

    async def get_preference(self, key: str, default: Any = None) -> Any:
        db = await get_db()
        try:
            async with db.execute(
                "SELECT value FROM preferences WHERE key = ?", (key,)
            ) as cursor:
                row = await cursor.fetchone()
        finally:
            await db.close()
        if not row:
            return default
        try:
            return json.loads(row["value"])
        except json.JSONDecodeError:
            return row["value"]

    async def get_all_preferences(self) -> Dict[str, Any]:
        db = await get_db()
        try:
            async with db.execute("SELECT key, value FROM preferences") as cursor:
                rows = await cursor.fetchall()
        finally:
            await db.close()
        result: Dict[str, Any] = {}
        for r in rows:
            try:
                result[r["key"]] = json.loads(r["value"])
            except json.JSONDecodeError:
                result[r["key"]] = r["value"]
        return result
