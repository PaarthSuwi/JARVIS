"""
OpenAI-Compatible LLM Provider
--------------------------------
Works with:
  - OpenAI (gpt-4o, gpt-4o-mini, etc.)
  - Azure OpenAI (set BASE_URL)
  - Ollama  (set BASE_URL=http://localhost:11434/v1, API_KEY=ollama)
  - LiteLLM / any OpenAI-compatible endpoint
"""

from __future__ import annotations

import json
from typing import Any, AsyncIterator, Dict, List, Optional

from openai import AsyncOpenAI, APIError, AuthenticationError, RateLimitError

from app.core.exceptions import LLMAuthError, LLMError, LLMRateLimitError
from app.core.logging import get_logger
from app.llm.base import BaseLLMProvider

logger = get_logger(__name__)


class OpenAIProvider(BaseLLMProvider):
    """Provider backed by OpenAI (or compatible) Chat Completions API."""

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str,
        max_tokens: int = 2048,
        temperature: float = 0.7,
    ) -> None:
        self._model = model
        self._max_tokens = max_tokens
        self._temperature = temperature
        self._client = AsyncOpenAI(api_key=api_key or "ollama", base_url=base_url)
        logger.info(f"OpenAIProvider initialised — model={model}, base_url={base_url}")

    @property
    def model_name(self) -> str:
        return self._model

    async def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        stream: bool = False,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """Non-streaming chat completion."""
        try:
            params: Dict[str, Any] = {
                "model": self._model,
                "messages": messages,
                "max_tokens": kwargs.get("max_tokens", self._max_tokens),
                "temperature": kwargs.get("temperature", self._temperature),
            }
            if tools:
                params["tools"] = tools
                params["tool_choice"] = "auto"

            resp = await self._client.chat.completions.create(**params)
            if not resp.choices:
                raise LLMError("LLM API returned empty choices.")
            choice = resp.choices[0]
            msg = choice.message

            # Normalise tool_calls to serialisable dicts
            tool_calls = None
            if msg.tool_calls:
                tool_calls = [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in msg.tool_calls
                ]

            return {
                "content": msg.content or "",
                "role": "assistant",
                "tool_calls": tool_calls,
                "finish_reason": choice.finish_reason,
                "model": resp.model,
                "usage": {
                    "prompt_tokens": resp.usage.prompt_tokens if resp.usage else 0,
                    "completion_tokens": resp.usage.completion_tokens if resp.usage else 0,
                },
            }

        except AuthenticationError as exc:
            raise LLMAuthError(f"Invalid API key: {exc}") from exc
        except RateLimitError as exc:
            raise LLMRateLimitError(f"Rate limit exceeded: {exc}") from exc
        except APIError as exc:
            raise LLMError(f"LLM API error: {exc}") from exc

    async def stream_chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> AsyncIterator[str]:
        """Stream chat tokens."""
        try:
            params: Dict[str, Any] = {
                "model": self._model,
                "messages": messages,
                "max_tokens": kwargs.get("max_tokens", self._max_tokens),
                "temperature": kwargs.get("temperature", self._temperature),
                "stream": True,
            }
            if tools:
                params["tools"] = tools
                params["tool_choice"] = "auto"

            async with await self._client.chat.completions.create(**params) as stream:
                async for chunk in stream:
                    delta = chunk.choices[0].delta if chunk.choices else None
                    if delta and delta.content:
                        yield delta.content

        except AuthenticationError as exc:
            raise LLMAuthError(f"Invalid API key: {exc}") from exc
        except RateLimitError as exc:
            raise LLMRateLimitError(f"Rate limit exceeded: {exc}") from exc
        except APIError as exc:
            raise LLMError(f"LLM API error: {exc}") from exc
