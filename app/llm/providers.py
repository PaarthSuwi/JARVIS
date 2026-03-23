"""
LLM Provider Factory
---------------------
Returns the correct provider instance based on MODEL_PROVIDER env var.
Adding a new provider: implement BaseLLMProvider and register it here.
"""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

from app.core.config import get_settings
from app.core.logging import get_logger

if TYPE_CHECKING:
    from app.llm.base import BaseLLMProvider

logger = get_logger(__name__)


@lru_cache(maxsize=1)
def get_llm_provider() -> "BaseLLMProvider":
    """Return a cached LLM provider instance."""
    settings = get_settings()
    provider = settings.model_provider.lower()

    if provider in ("openai", "azure", "ollama", "custom", "litellm"):
        from app.llm.openai_provider import OpenAIProvider

        return OpenAIProvider(
            api_key=settings.api_key,
            model=settings.model_name,
            base_url=settings.base_url,
            max_tokens=settings.max_tokens,
            temperature=settings.temperature,
        )

    # Future: anthropic, cohere, gemini, etc.
    logger.warning(f"Unknown provider '{provider}', falling back to OpenAI-compatible.")
    from app.llm.openai_provider import OpenAIProvider

    return OpenAIProvider(
        api_key=settings.api_key,
        model=settings.model_name,
        base_url=settings.base_url,
        max_tokens=settings.max_tokens,
        temperature=settings.temperature,
    )
