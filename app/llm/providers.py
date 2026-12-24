"""
LLM Provider Factory
---------------------
Returns the correct provider instance based on MODEL_PROVIDER env var.
Supports:
  - offline / local / fallback : Deterministic zero-cost local provider
  - openai / azure / litellm   : OpenAI-compatible API (falls back to offline if no API_KEY)
  - google / gemini            : Gemini via Google's OpenAI-compatible endpoint (falls back to offline if no API_KEY)
  - ollama                     : Local Ollama OpenAI-compatible server
  - custom                     : Any OpenAI-compatible endpoint via BASE_URL
"""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

from app.core.config import get_settings
from app.core.logging import get_logger

if TYPE_CHECKING:
    from app.llm.base import BaseLLMProvider

logger = get_logger(__name__)

_PLACEHOLDER_KEYS = {
    "",
    "your-api-key-here",
    "sk-your-key-here",
    "changeme",
    "none",
    "null",
}

_GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
_OLLAMA_DEFAULT_BASE_URL = "http://localhost:11434/v1"
_OPENAI_DEFAULT_BASE_URL = "https://api.openai.com/v1"


def _has_real_key(api_key: str) -> bool:
    return api_key.strip().lower() not in _PLACEHOLDER_KEYS


@lru_cache(maxsize=1)
def get_llm_provider() -> "BaseLLMProvider":
    """Return a cached LLM provider instance."""
    settings = get_settings()
    provider = settings.model_provider.strip().lower()
    api_key = settings.api_key.strip()

    if provider in ("offline", "local", "mock", "fallback"):
        from app.llm.offline_provider import OfflineFallbackProvider

        model = settings.model_name or "jarvis-offline"
        return OfflineFallbackProvider(model=model)

    if provider in ("google", "gemini"):
        if not _has_real_key(api_key):
            logger.info(
                "[LLM] No API_KEY configured for Gemini — using OfflineFallbackProvider."
            )
            from app.llm.offline_provider import OfflineFallbackProvider

            return OfflineFallbackProvider(model="jarvis-offline")

        from app.llm.openai_provider import OpenAIProvider

        base_url = (
            _GEMINI_OPENAI_BASE_URL
            if settings.base_url.rstrip("/") == _OPENAI_DEFAULT_BASE_URL.rstrip("/")
            else settings.base_url
        )
        model = settings.model_name.removeprefix("models/")
        if model == "jarvis-offline":
            model = "gemini-2.0-flash"
        return OpenAIProvider(
            api_key=api_key,
            model=model,
            base_url=base_url,
            max_tokens=settings.max_tokens,
            temperature=settings.temperature,
        )

    if provider == "ollama":
        from app.llm.openai_provider import OpenAIProvider

        base_url = (
            _OLLAMA_DEFAULT_BASE_URL
            if settings.base_url.rstrip("/") == _OPENAI_DEFAULT_BASE_URL.rstrip("/")
            else settings.base_url
        )
        model = "llama3.2" if settings.model_name == "jarvis-offline" else settings.model_name
        return OpenAIProvider(
            api_key=api_key or "ollama",
            model=model,
            base_url=base_url,
            max_tokens=settings.max_tokens,
            temperature=settings.temperature,
        )

    if provider in ("openai", "azure", "custom", "litellm"):
        is_custom_local = (
            provider == "custom"
            and settings.base_url.rstrip("/") != _OPENAI_DEFAULT_BASE_URL.rstrip("/")
        )
        if not _has_real_key(api_key) and not is_custom_local:
            logger.info(
                f"[LLM] No API_KEY configured for '{provider}' — using OfflineFallbackProvider."
            )
            from app.llm.offline_provider import OfflineFallbackProvider

            return OfflineFallbackProvider(model="jarvis-offline")

        from app.llm.openai_provider import OpenAIProvider

        model = "gpt-4o-mini" if settings.model_name == "jarvis-offline" else settings.model_name
        return OpenAIProvider(
            api_key=api_key or "local",
            model=model,
            base_url=settings.base_url,
            max_tokens=settings.max_tokens,
            temperature=settings.temperature,
        )

    logger.warning(f"Unknown provider '{provider}', falling back to OfflineFallbackProvider.")
    from app.llm.offline_provider import OfflineFallbackProvider

    return OfflineFallbackProvider(model="jarvis-offline")
