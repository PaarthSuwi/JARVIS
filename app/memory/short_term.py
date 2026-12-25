"""
Short-Term Memory — In-Process Conversation Buffer
----------------------------------------------------
Holds the active context window for the current conversation.
Acts as the sliding window fed to the LLM on every turn.
"""

from __future__ import annotations

from collections import deque
from typing import Any, Deque, Dict, List, Optional

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class ShortTermMemory:
    """Thread-safe in-memory message buffer per conversation."""

    def __init__(self, max_messages: Optional[int] = None) -> None:
        settings = get_settings()
        self._max = max_messages or settings.context_window_size
        # conversation_id → deque of message dicts
        self._buffers: Dict[str, Deque[Dict[str, Any]]] = {}

    # ── Public API ────────────────────────────────────────────

    def add_message(self, conversation_id: str, message: Dict[str, Any]) -> None:
        """Append a message to the buffer. Evicts oldest if over limit."""
        buf = self._get_or_create(conversation_id)
        buf.append(message)
        logger.debug(
            f"[STM] +msg conv={conversation_id} role={message.get('role')} "
            f"len={len(buf)}"
        )

    def get_context(self, conversation_id: str) -> List[Dict[str, Any]]:
        """Return all messages for this conversation (in order)."""
        return list(self._get_or_create(conversation_id))

    def has_conversation(self, conversation_id: str) -> bool:
        """Return True if an active STM buffer exists for this conversation."""
        return conversation_id in self._buffers

    def clear(self, conversation_id: str) -> None:
        """Clear context for a conversation."""
        if conversation_id in self._buffers:
            self._buffers[conversation_id].clear()

    def remove_conversation(self, conversation_id: str) -> None:
        """Remove conversation buffer entirely."""
        self._buffers.pop(conversation_id, None)

    def load_history(
        self, conversation_id: str, messages: List[Dict[str, Any]]
    ) -> None:
        """Seed the buffer with messages from long-term storage."""
        buf = self._get_or_create(conversation_id)
        buf.clear()
        # Only load up to max (most recent)
        for msg in messages[-self._max :]:
            buf.append(msg)
        logger.debug(
            f"[STM] Loaded {len(buf)} messages for conv={conversation_id}"
        )

    # ── Internal ──────────────────────────────────────────────

    def _get_or_create(self, conversation_id: str) -> Deque[Dict[str, Any]]:
        if conversation_id not in self._buffers:
            self._buffers[conversation_id] = deque(maxlen=self._max)
        return self._buffers[conversation_id]
