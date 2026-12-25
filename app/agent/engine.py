"""
JARVIS Agent Engine
--------------------
The core reasoning loop:
  1. Build context (system prompt + conversation history)
  2. Call LLM
  3. If tool calls → execute → feed results back → repeat
  4. Return final natural-language response

Implements a ReAct-style loop with configurable max iterations.
"""

from __future__ import annotations

import json
from typing import Any, AsyncIterator, Dict, List, Optional

from app.agent.executor import ToolExecutor
from app.core.config import get_settings
from app.core.exceptions import AgentError, LLMError, MaxIterationsError
from app.core.logging import get_logger
from app.llm.offline_provider import OfflineFallbackProvider
from app.llm.providers import get_llm_provider
from app.memory.service import MemoryService
from app.models.chat import ChatResponse, Role
from app.tools.registry import get_tool_registry

logger = get_logger(__name__)

MAX_ITERATIONS = 8  # Prevent infinite tool-call loops


class AgentEngine:
    """Main agent engine that drives the JARVIS reasoning loop."""

    def __init__(self, memory_service: MemoryService) -> None:
        self._memory = memory_service
        self._llm = get_llm_provider()
        self._fallback_llm: Optional[OfflineFallbackProvider] = None
        self._executor = ToolExecutor()
        self._registry = get_tool_registry()
        self._settings = get_settings()
        logger.info(
            f"[Agent] Engine initialised — model={self._llm.model_name} "
            f"tools={self._registry.list_names()}"
        )

    def _get_fallback_llm(self) -> OfflineFallbackProvider:
        if self._fallback_llm is None:
            self._fallback_llm = OfflineFallbackProvider(model="jarvis-offline")
        return self._fallback_llm

    async def _llm_chat_with_fallback(
        self, messages: List[Dict[str, Any]], tools: Optional[List[Dict[str, Any]]]
    ) -> Dict[str, Any]:
        try:
            return await self._llm.chat(messages=messages, tools=tools)
        except LLMError as exc:
            if isinstance(self._llm, OfflineFallbackProvider):
                raise
            logger.warning(
                f"[Agent] Online LLM '{self._llm.model_name}' unavailable ({exc}); "
                "falling back to OfflineFallbackProvider."
            )
            return await self._get_fallback_llm().chat(messages=messages, tools=tools)

    def _build_system_prompt(self) -> str:
        """Construct the system prompt with persona + tool awareness."""
        persona = self._settings.jarvis_persona
        tool_names = ", ".join(self._registry.list_names())
        return (
            f"{persona}\n\n"
            f"Available tools: {tool_names}.\n"
            f"Use tools when they provide more accurate or up-to-date information "
            f"than what you can reason about alone. "
            f"Always respond in clear, concise language."
        )

    async def chat(
        self,
        user_message: str,
        conversation_id: str,
        enable_tools: bool = True,
        stream: bool = False,
    ) -> ChatResponse:
        """Process a user message and return the agent's response."""
        # Save user message
        await self._memory.add_user_message(conversation_id, user_message)

        # Auto-title on first message
        count = await self._memory.get_message_count(conversation_id)
        if count <= 1:
            await self._memory.auto_title_conversation(conversation_id, user_message)

        # Build messages for LLM
        system_msg = {"role": "system", "content": self._build_system_prompt()}
        history = self._memory.get_context(conversation_id)
        messages = [system_msg] + history

        # Get tools if enabled
        tools = self._registry.to_openai_tools() if enable_tools else None

        # Run the agentic loop
        tools_used: List[str] = []
        final_response = ""
        finish_reason = "stop"

        for iteration in range(MAX_ITERATIONS):
            logger.debug(f"[Agent] Iteration {iteration + 1}/{MAX_ITERATIONS}")

            llm_response = await self._llm_chat_with_fallback(messages=messages, tools=tools)
            finish_reason = llm_response.get("finish_reason", "stop")
            content = llm_response.get("content", "")
            raw_tool_calls = llm_response.get("tool_calls")

            # If no tool calls → we have the final answer
            if not raw_tool_calls:
                final_response = content or "I'm not sure how to respond to that."
                break

            # There are tool calls to execute
            tool_names = [
                tc.get("function", {}).get("name", "unknown")
                if isinstance(tc, dict)
                else "unknown"
                for tc in raw_tool_calls
            ]
            logger.info(f"[Agent] Tool calls requested: {tool_names}")

            # Add assistant message with tool_calls to context
            self._memory.add_assistant_tool_call_to_context(
                conversation_id, content, raw_tool_calls
            )
            messages.append(
                {"role": "assistant", "content": content, "tool_calls": raw_tool_calls}
            )

            # Execute tools
            results = await self._executor.execute_tool_calls(raw_tool_calls)

            # Add tool results to messages
            for res in results:
                result_content = (
                    json.dumps(res.result, default=str)
                    if res.result is not None
                    else f"Error: {res.error}"
                )
                tool_msg = {
                    "role": "tool",
                    "tool_call_id": res.tool_call_id,
                    "name": res.tool_name,
                    "content": result_content,
                }
                messages.append(tool_msg)
                await self._memory.add_tool_result(
                    conversation_id,
                    res.tool_call_id,
                    res.tool_name,
                    result_content,
                )
                tools_used.append(res.tool_name)
        else:
            # Exceeded max iterations
            logger.warning(f"[Agent] Max iterations ({MAX_ITERATIONS}) reached")
            final_response = (
                "I've been processing this for a while. "
                "Here's what I found: "
                + (content or "Unable to complete the request.")
            )

        # Persist assistant's final response
        msg_id = await self._memory.add_assistant_message(
            conversation_id, final_response, metadata={"tools_used": tools_used}
        )

        logger.info(
            f"[Agent] ✓ Response ready — "
            f"conv={conversation_id} tools={tools_used}"
        )

        return ChatResponse(
            conversation_id=conversation_id,
            message_id=msg_id,
            response=final_response,
            role=Role.ASSISTANT,
            tools_used=list(set(tools_used)),
            model=self._llm.model_name,
            finish_reason=finish_reason,
        )

    async def stream_chat(
        self,
        user_message: str,
        conversation_id: str,
        enable_tools: bool = True,
    ) -> AsyncIterator[str]:
        """Stream chat response token by token, running tools first when enabled."""
        if enable_tools:
            chat_response = await self.chat(
                user_message=user_message,
                conversation_id=conversation_id,
                enable_tools=True,
                stream=False,
            )
            words = chat_response.response.split(" ")
            for i, word in enumerate(words):
                yield word if i == len(words) - 1 else word + " "
            return

        await self._memory.add_user_message(conversation_id, user_message)

        count = await self._memory.get_message_count(conversation_id)
        if count <= 1:
            await self._memory.auto_title_conversation(conversation_id, user_message)

        system_msg = {"role": "system", "content": self._build_system_prompt()}
        history = self._memory.get_context(conversation_id)
        messages = [system_msg] + history

        chunks: List[str] = []
        completed = False
        try:
            try:
                async for token in self._llm.stream_chat(messages=messages):
                    chunks.append(token)
                    yield token
            except LLMError as exc:
                if isinstance(self._llm, OfflineFallbackProvider) or chunks:
                    raise
                logger.warning(
                    f"[Agent] Online stream '{self._llm.model_name}' unavailable ({exc}); "
                    "falling back to OfflineFallbackProvider."
                )
                async for token in self._get_fallback_llm().stream_chat(messages=messages):
                    chunks.append(token)
                    yield token
            completed = True
        finally:
            full_response = "".join(chunks)
            if completed and full_response:
                await self._memory.add_assistant_message(conversation_id, full_response)
