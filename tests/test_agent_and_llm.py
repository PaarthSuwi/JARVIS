"""
Tests for LLM providers, OfflineFallbackProvider, ToolExecutor, AgentEngine, and ChatService.
"""

from __future__ import annotations

import json
import os
from unittest.mock import AsyncMock, patch

import pytest


def _clear_caches():
    from app.core.config import get_settings
    from app.llm.providers import get_llm_provider
    from app.memory.service import get_memory_service
    from app.services.chat_service import get_chat_service
    from app.tools.registry import get_tool_registry

    get_settings.cache_clear()
    get_llm_provider.cache_clear()
    get_memory_service.cache_clear()
    get_chat_service.cache_clear()
    get_tool_registry.cache_clear()


@pytest.fixture(autouse=True)
def reset_provider_caches():
    _clear_caches()
    yield
    _clear_caches()


# ── Provider Factory Tests ────────────────────────────────────

def test_provider_factory_offline_default(monkeypatch):
    from app.llm.offline_provider import OfflineFallbackProvider
    from app.llm.providers import get_llm_provider

    monkeypatch.setenv("MODEL_PROVIDER", "offline")
    monkeypatch.setenv("API_KEY", "")
    _clear_caches()

    provider = get_llm_provider()
    assert isinstance(provider, OfflineFallbackProvider)


def test_provider_factory_openai_empty_key_falls_back_to_offline(monkeypatch):
    from app.llm.offline_provider import OfflineFallbackProvider
    from app.llm.providers import get_llm_provider

    monkeypatch.setenv("MODEL_PROVIDER", "openai")
    monkeypatch.setenv("API_KEY", "")
    _clear_caches()

    provider = get_llm_provider()
    assert isinstance(provider, OfflineFallbackProvider)


def test_provider_factory_google_with_empty_key_falls_back_to_offline(monkeypatch):
    from app.llm.offline_provider import OfflineFallbackProvider
    from app.llm.providers import get_llm_provider

    monkeypatch.setenv("MODEL_PROVIDER", "google")
    monkeypatch.setenv("API_KEY", "")
    _clear_caches()

    provider = get_llm_provider()
    assert isinstance(provider, OfflineFallbackProvider)


def test_provider_factory_google_with_key_uses_gemini_endpoint(monkeypatch):
    from app.llm.openai_provider import OpenAIProvider
    from app.llm.providers import get_llm_provider

    monkeypatch.setenv("MODEL_PROVIDER", "google")
    monkeypatch.setenv("API_KEY", "dummy-byok-key")
    monkeypatch.setenv("BASE_URL", "https://api.openai.com/v1")
    monkeypatch.setenv("MODEL_NAME", "models/gemini-2.0-flash")
    _clear_caches()

    provider = get_llm_provider()
    assert isinstance(provider, OpenAIProvider)
    assert provider.model_name == "gemini-2.0-flash"
    assert "generativelanguage.googleapis.com" in str(provider._client.base_url)


def test_provider_factory_ollama_uses_local_url(monkeypatch):
    from app.llm.openai_provider import OpenAIProvider
    from app.llm.providers import get_llm_provider

    monkeypatch.setenv("MODEL_PROVIDER", "ollama")
    monkeypatch.setenv("API_KEY", "")
    monkeypatch.setenv("BASE_URL", "https://api.openai.com/v1")
    monkeypatch.setenv("MODEL_NAME", "llama3.2")
    _clear_caches()

    provider = get_llm_provider()
    assert isinstance(provider, OpenAIProvider)
    assert "localhost:11434" in str(provider._client.base_url)


def test_provider_factory_free_online_presets(monkeypatch):
    from app.llm.openai_provider import OpenAIProvider
    from app.llm.providers import get_llm_provider

    monkeypatch.setenv("MODEL_PROVIDER", "groq")
    monkeypatch.setenv("API_KEY", "dummy-groq-key")
    monkeypatch.setenv("BASE_URL", "https://api.openai.com/v1")
    monkeypatch.setenv("MODEL_NAME", "jarvis-offline")
    _clear_caches()

    groq_provider = get_llm_provider()
    assert isinstance(groq_provider, OpenAIProvider)
    assert groq_provider.model_name == "llama-3.3-70b-versatile"
    assert "api.groq.com" in str(groq_provider._client.base_url)

    monkeypatch.setenv("MODEL_PROVIDER", "openrouter")
    monkeypatch.setenv("API_KEY", "dummy-or-key")
    monkeypatch.setenv("BASE_URL", "https://api.openai.com/v1")
    monkeypatch.setenv("MODEL_NAME", "jarvis-offline")
    _clear_caches()

    or_provider = get_llm_provider()
    assert isinstance(or_provider, OpenAIProvider)
    assert or_provider.model_name.endswith(":free")
    assert "openrouter.ai" in str(or_provider._client.base_url)


@pytest.mark.asyncio
async def test_agent_engine_falls_back_to_offline_on_llm_error(monkeypatch, temp_db):
    from app.agent.engine import AgentEngine
    from app.core.exceptions import LLMRateLimitError
    from app.memory.database import init_db_sync
    from app.memory.service import MemoryService

    monkeypatch.setenv("MODEL_PROVIDER", "groq")
    monkeypatch.setenv("API_KEY", "dummy-groq-key")
    _clear_caches()
    init_db_sync()

    memory = MemoryService()
    cid = await memory.start_conversation()
    engine = AgentEngine(memory)

    with patch.object(engine._llm, "chat", new=AsyncMock(side_effect=LLMRateLimitError("429 quota"))):
        resp = await engine.chat("What time is it?", cid, enable_tools=True)
        assert "get_time" in resp.tools_used
        assert resp.response


# ── OfflineFallbackProvider Tests ─────────────────────────────

@pytest.mark.asyncio
async def test_offline_provider_direct_and_stream():
    from app.llm.offline_provider import OfflineFallbackProvider

    provider = OfflineFallbackProvider()
    res = await provider.chat([{"role": "user", "content": "Hello JARVIS"}])
    assert res["finish_reason"] == "stop"
    assert res["tool_calls"] is None
    assert "offline" in res["content"].lower()

    tokens = []
    async for tok in provider.stream_chat([{"role": "user", "content": "status"}]):
        tokens.append(tok)
    joined = "".join(tokens)
    assert "offline" in joined.lower()


@pytest.mark.asyncio
async def test_offline_provider_tool_intent_and_formatting():
    from app.llm.offline_provider import OfflineFallbackProvider
    from app.tools.registry import get_tool_registry

    provider = OfflineFallbackProvider()
    tools = get_tool_registry().to_openai_tools()

    first = await provider.chat(
        [{"role": "user", "content": "What time is it?"}],
        tools=tools,
    )
    assert first["tool_calls"] is not None
    assert first["tool_calls"][0]["function"]["name"] == "get_time"

    second = await provider.chat(
        [
            {"role": "user", "content": "What time is it?"},
            {"role": "assistant", "content": "", "tool_calls": first["tool_calls"]},
            {
                "role": "tool",
                "tool_call_id": first["tool_calls"][0]["id"],
                "name": "get_time",
                "content": json.dumps(
                    {
                        "date": "2026-12-24",
                        "time": "12:00:00",
                        "day_of_week": "Thursday",
                        "timezone": "UTC",
                    }
                ),
            },
        ],
        tools=tools,
    )
    assert second["tool_calls"] is None
    assert "12:00:00" in second["content"]
    assert "Thursday" in second["content"]


# ── ToolExecutor Tests ────────────────────────────────────────

@pytest.mark.asyncio
async def test_tool_executor_handles_valid_bad_json_and_missing():
    from app.agent.executor import ToolExecutor

    executor = ToolExecutor()
    results = await executor.execute_tool_calls(
        [
            {
                "id": "tc1",
                "type": "function",
                "function": {"name": "get_time", "arguments": "{not-valid-json"},
            },
            {
                "id": "tc2",
                "type": "function",
                "function": {"name": "missing_tool", "arguments": "{}"},
            },
            {
                "id": "tc3",
                "type": "function",
                "function": {"name": "get_time", "arguments": "[1, 2]"},
            },
            {
                "id": "tc4",
                "type": "function",
                "function": {"name": "get_time", "arguments": '{"self": "x"}'},
            },
            {
                "id": "tc5",
                "type": "function",
                "function": {"name": "get_time", "arguments": "{}"},
            },
        ]
    )
    assert len(results) == 5
    assert results[0].error is not None and "invalid json" in results[0].error.lower()
    assert results[1].error is not None and "not found" in results[1].error.lower()
    assert results[2].error is not None and "object" in results[2].error.lower()
    assert results[3].error is not None and "self" in results[3].error.lower()
    assert results[4].error is None
    assert "datetime" in results[4].result


@pytest.mark.asyncio
async def test_openai_provider_empty_choices_and_stm_preserves_tool_context(monkeypatch, temp_db):
    from types import SimpleNamespace
    from app.core.exceptions import LLMError
    from app.llm.openai_provider import OpenAIProvider
    from app.memory.database import init_db_sync
    from app.memory.service import MemoryService

    provider = OpenAIProvider(api_key="dummy", model="gpt-4o-mini", base_url="https://api.openai.com/v1")
    empty_resp = SimpleNamespace(choices=[], model="gpt-4o-mini", usage=None)
    with patch.object(
        provider._client.chat.completions,
        "create",
        new=AsyncMock(return_value=empty_resp),
    ):
        with pytest.raises(LLMError):
            await provider.chat([{"role": "user", "content": "hi"}])

    init_db_sync()
    mem = MemoryService()
    cid = await mem.start_conversation()
    await mem.add_user_message(cid, "check time")
    mem.add_assistant_tool_call_to_context(
        cid, "", [{"id": "t1", "type": "function", "function": {"name": "get_time", "arguments": "{}"}}]
    )
    assert await mem.ensure_conversation(cid) == cid
    ctx = mem.get_context(cid)
    assert any(m.get("tool_calls") for m in ctx)


# ── AgentEngine & ChatService Tests ───────────────────────────

@pytest.mark.asyncio
async def test_chat_service_offline_end_to_end(monkeypatch, temp_db):
    from app.memory.database import init_db_sync
    from app.models.chat import ChatRequest
    from app.services.chat_service import ChatService

    monkeypatch.setenv("MODEL_PROVIDER", "offline")
    monkeypatch.setenv("API_KEY", "")
    _clear_caches()
    init_db_sync()

    service = ChatService()
    resp = await service.handle_message(
        ChatRequest(message="What time is it?", enable_tools=True)
    )
    assert resp.conversation_id
    assert "get_time" in resp.tools_used
    assert resp.response

    # Verify history persisted in memory
    msgs = await service._memory.get_messages(resp.conversation_id)
    assert len(msgs) == 2
    assert msgs[0]["role"] == "user"
    assert msgs[1]["role"] == "assistant"


@pytest.mark.asyncio
async def test_agent_engine_max_iterations_guard(monkeypatch, temp_db):
    from app.agent.engine import AgentEngine, MAX_ITERATIONS
    from app.memory.database import init_db_sync
    from app.memory.service import MemoryService

    monkeypatch.setenv("MODEL_PROVIDER", "offline")
    _clear_caches()
    init_db_sync()

    memory = MemoryService()
    cid = await memory.start_conversation()
    engine = AgentEngine(memory)

    loop_call = {
        "content": "",
        "role": "assistant",
        "tool_calls": [
            {"id": "loop_1", "type": "function", "function": {"name": "get_time", "arguments": "{}"}}
        ],
        "finish_reason": "tool_calls",
        "model": "mock",
        "usage": {},
    }
    with patch.object(engine._llm, "chat", new=AsyncMock(return_value=loop_call)) as mocked:
        resp = await engine.chat("Loop forever", cid, enable_tools=True)
        assert mocked.await_count == MAX_ITERATIONS
        assert "while" in resp.response.lower()
