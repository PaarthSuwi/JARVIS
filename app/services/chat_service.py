"""
Chat Service
-------------
Orchestrates the full chat pipeline:
  request → ensure conversation → agent → response
Used by both the REST API and the terminal UI.
"""

from __future__ import annotations

from functools import lru_cache
from typing import AsyncIterator, Optional

from app.agent.engine import AgentEngine
from app.core.logging import get_logger
from app.memory.service import MemoryService, get_memory_service
from app.models.chat import ChatRequest, ChatResponse

logger = get_logger(__name__)


class ChatService:
    """Thin orchestration layer over the agent engine."""

    def __init__(self, memory_service: Optional[MemoryService] = None) -> None:
        self._memory = memory_service or get_memory_service()
        self._agent = AgentEngine(self._memory)

    async def handle_message(self, request: ChatRequest) -> ChatResponse:
        """Process a chat request end-to-end."""
        # Ensure conversation exists (create if needed)
        conv_id = await self._memory.ensure_conversation(request.conversation_id)

        logger.info(
            f"[ChatService] Processing message conv={conv_id} "
            f"tools={request.enable_tools}"
        )

        response = await self._agent.chat(
            user_message=request.message,
            conversation_id=conv_id,
            enable_tools=request.enable_tools,
            stream=False,
        )
        return response

    async def prepare_stream(
        self, request: ChatRequest
    ) -> tuple[str, AsyncIterator[str]]:
        """Ensure conversation exists and return (conversation_id, token_stream)."""
        conv_id = await self._memory.ensure_conversation(request.conversation_id)
        stream = self._agent.stream_chat(
            user_message=request.message,
            conversation_id=conv_id,
            enable_tools=request.enable_tools,
        )
        return conv_id, stream

    async def stream_response(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        enable_tools: bool = True,
    ) -> AsyncIterator[str]:
        """Stream a response token by token."""
        conv_id = await self._memory.ensure_conversation(conversation_id)
        async for token in self._agent.stream_chat(
            user_message=message,
            conversation_id=conv_id,
            enable_tools=enable_tools,
        ):
            yield token


@lru_cache(maxsize=1)
def get_chat_service() -> ChatService:
    return ChatService()
