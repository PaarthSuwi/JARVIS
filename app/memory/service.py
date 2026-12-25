"""
Memory Service Layer
---------------------
Single entry point for all memory operations.
Coordinates short-term (in-memory) + long-term (SQLite) + vector (optional).
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict, List, Optional
from uuid import uuid4

from app.core.config import get_settings
from app.core.logging import get_logger
from app.memory.long_term import LongTermMemory
from app.memory.short_term import ShortTermMemory
from app.memory.vector import VectorMemory

logger = get_logger(__name__)


class MemoryService:
    """Unified memory interface used by the agent and API layer."""

    def __init__(self) -> None:
        self._stm = ShortTermMemory()
        self._ltm = LongTermMemory()
        self._vector = VectorMemory()
        logger.info(
            f"[MemoryService] Initialised — "
            f"vector={'enabled' if self._vector.available else 'disabled'}"
        )

    # ── Conversation lifecycle ────────────────────────────────

    async def start_conversation(
        self,
        conversation_id: Optional[str] = None,
        title: Optional[str] = None,
    ) -> str:
        """Create a new conversation in LTM and return its ID."""
        cid = conversation_id or str(uuid4())
        await self._ltm.create_conversation(
            title=title, conversation_id=cid
        )
        return cid

    async def load_conversation(self, conversation_id: str) -> bool:
        """Load conversation history from LTM into STM. Returns False if not found."""
        conv = await self._ltm.get_conversation(conversation_id)
        if not conv:
            return False
        messages = await self._ltm.get_messages(conversation_id)
        stm_messages = [
            {"role": m["role"], "content": m["content"]} for m in messages
        ]
        self._stm.load_history(conversation_id, stm_messages)
        return True

    async def ensure_conversation(self, conversation_id: Optional[str] = None) -> str:
        """Return an existing conv ID or create a new one without clobbering active STM."""
        cid_clean = conversation_id.strip() if conversation_id else None
        if cid_clean:
            conv = await self._ltm.get_conversation(cid_clean)
            if conv:
                if not self._stm.has_conversation(cid_clean):
                    await self.load_conversation(cid_clean)
                return cid_clean
        # Create fresh
        cid = str(uuid4())
        await self.start_conversation(conversation_id=cid)
        return cid

    async def list_conversations(
        self, limit: int = 50, offset: int = 0
    ) -> List[Dict[str, Any]]:
        return await self._ltm.list_conversations(limit, offset)

    async def get_conversation(
        self, conversation_id: str
    ) -> Optional[Dict[str, Any]]:
        return await self._ltm.get_conversation(conversation_id)

    async def delete_conversation(self, conversation_id: str) -> bool:
        deleted = await self._ltm.delete_conversation(conversation_id)
        self._stm.remove_conversation(conversation_id)
        return deleted

    # ── Message operations ────────────────────────────────────

    async def add_user_message(
        self, conversation_id: str, content: str
    ) -> str:
        """Store user message in both STM and LTM."""
        self._stm.add_message(conversation_id, {"role": "user", "content": content})
        mid = await self._ltm.save_message(conversation_id, "user", content)
        # Optionally index in vector memory
        if self._vector.available:
            await self._vector.add_memory(
                memory_id=mid,
                text=content,
                metadata={"conversation_id": conversation_id, "role": "user"},
            )
        return mid

    async def add_assistant_message(
        self, conversation_id: str, content: str, metadata: Optional[Dict] = None
    ) -> str:
        """Store assistant response in both STM and LTM."""
        self._stm.add_message(
            conversation_id, {"role": "assistant", "content": content}
        )
        mid = await self._ltm.save_message(
            conversation_id, "assistant", content, metadata
        )
        return mid

    async def add_tool_result(
        self,
        conversation_id: str,
        tool_call_id: str,
        tool_name: str,
        result: str,
    ) -> None:
        """Add a tool result to STM context."""
        self._stm.add_message(
            conversation_id,
            {
                "role": "tool",
                "tool_call_id": tool_call_id,
                "name": tool_name,
                "content": result,
            },
        )

    def get_context(self, conversation_id: str) -> List[Dict[str, Any]]:
        """Return current STM context for LLM."""
        return self._stm.get_context(conversation_id)

    def add_assistant_tool_call_to_context(
        self,
        conversation_id: str,
        content: str,
        tool_calls: List[Dict[str, Any]],
    ) -> None:
        """Add the assistant's tool-call message to STM (not persisted separately)."""
        msg: Dict[str, Any] = {
            "role": "assistant",
            "content": content,
            "tool_calls": tool_calls,
        }
        self._stm.add_message(conversation_id, msg)

    # ── History retrieval ─────────────────────────────────────

    async def get_messages(
        self, conversation_id: str, limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        return await self._ltm.get_messages(conversation_id, limit=limit)

    async def get_message_count(self, conversation_id: str) -> int:
        return await self._ltm.get_message_count(conversation_id)

    # ── Preferences ───────────────────────────────────────────

    async def set_preference(self, key: str, value: Any) -> None:
        await self._ltm.set_preference(key, value)

    async def get_preference(self, key: str, default: Any = None) -> Any:
        return await self._ltm.get_preference(key, default)

    async def get_all_preferences(self) -> Dict[str, Any]:
        return await self._ltm.get_all_preferences()

    # ── Semantic search ───────────────────────────────────────

    async def semantic_search(
        self, query: str, top_k: int = 5
    ) -> List[Dict[str, Any]]:
        if not self._vector.available:
            return []
        return await self._vector.search(query, top_k=top_k)

    # ── Auto-title ────────────────────────────────────────────

    async def auto_title_conversation(
        self, conversation_id: str, first_user_message: str
    ) -> None:
        """Set a title from the first user message (truncated)."""
        title = (
            first_user_message[:60] + "…"
            if len(first_user_message) > 60
            else first_user_message
        )
        await self._ltm.update_conversation_title(conversation_id, title)


@lru_cache(maxsize=1)
def get_memory_service() -> MemoryService:
    """Return cached singleton MemoryService."""
    return MemoryService()
