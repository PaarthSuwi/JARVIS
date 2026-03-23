"""
Abstract LLM Provider Interface
---------------------------------
All LLM backends must implement this interface.
Swap providers by changing MODEL_PROVIDER in .env.
"""

from __future__ import annotations

import abc
from typing import Any, AsyncIterator, Dict, List, Optional


class BaseLLMProvider(abc.ABC):
    """Abstract base class for LLM providers."""

    @abc.abstractmethod
    async def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        stream: bool = False,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """Send a chat completion request.

        Args:
            messages: List of message dicts (role, content).
            tools:    Optional list of tool schemas (OpenAI format).
            stream:   If True, returns a streaming response.

        Returns:
            Standardised response dict:
            {
                "content": str,
                "role": "assistant",
                "tool_calls": [...] | None,
                "finish_reason": str,
                "model": str,
                "usage": {...},
            }
        """

    @abc.abstractmethod
    async def stream_chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> AsyncIterator[str]:
        """Stream chat tokens one by one."""

    @property
    @abc.abstractmethod
    def model_name(self) -> str:
        """Return the model identifier string."""
