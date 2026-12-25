"""
Tests for the FastAPI endpoints.
These tests mock the LLM to avoid real API calls.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import AsyncClient


# ── Health ────────────────────────────────────────────────────

def test_health(client):
    """Health endpoint should return 200."""
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "version" in data


def test_root(client):
    """Root endpoint should return app info."""
    resp = client.get("/")
    assert resp.status_code == 200
    data = resp.json()
    assert "name" in data
    assert data["status"] == "running"


# ── Tools ─────────────────────────────────────────────────────

def test_list_tools(client):
    """Tools endpoint should return a list of available tools."""
    resp = client.get("/tools")
    assert resp.status_code == 200
    tools = resp.json()
    assert isinstance(tools, list)
    assert len(tools) >= 5
    names = [t["name"] for t in tools]
    assert "get_time" in names
    assert "run_python" in names


def test_execute_get_time(client):
    """Direct tool execution via API."""
    resp = client.post(
        "/tools/execute",
        json={"tool_name": "get_time", "arguments": {}},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert "datetime" in data["result"]


def test_execute_unknown_tool(client):
    """Executing an unknown tool should return success=False."""
    resp = client.post(
        "/tools/execute",
        json={"tool_name": "tool_that_does_not_exist", "arguments": {}},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is False
    assert data["error"] is not None


# ── Memory ────────────────────────────────────────────────────

def test_list_conversations_empty(client):
    """Memory endpoint should return a list (possibly empty)."""
    resp = client.get("/memory/conversations")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_set_and_get_preference(client):
    """Preferences round-trip."""
    # Set
    resp = client.post(
        "/memory/preferences",
        json={"key": "test_pref", "value": "test_value"},
    )
    assert resp.status_code == 200

    # Get all
    resp = client.get("/memory/preferences")
    assert resp.status_code == 200
    prefs = resp.json()
    assert "test_pref" in prefs
    assert prefs["test_pref"] == "test_value"


# ── Chat (mocked LLM) ─────────────────────────────────────────

@pytest.mark.asyncio
async def test_chat_endpoint_mocked(async_client: AsyncClient):
    """Chat endpoint should process a message and return a response."""
    mock_response = {
        "content": "The time is 12:00 UTC.",
        "role": "assistant",
        "tool_calls": None,
        "finish_reason": "stop",
        "model": "gpt-4o-mini",
        "usage": {"prompt_tokens": 10, "completion_tokens": 20},
    }

    with patch(
        "app.llm.openai_provider.OpenAIProvider.chat",
        new_callable=AsyncMock,
        return_value=mock_response,
    ):
        # Clear caches to pick up mock
        from app.services.chat_service import get_chat_service
        get_chat_service.cache_clear()

        resp = await async_client.post(
            "/chat",
            json={
                "message": "What time is it?",
                "enable_tools": False,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "response" in data
        assert "conversation_id" in data
        assert data["response"] == "The time is 12:00 UTC."


def test_conversation_lifecycle_and_404(client):
    """Create, fetch, delete conversation and verify 404 for unknown ID."""
    create_resp = client.post("/memory/conversations", json={"title": "API Test Conv"})
    assert create_resp.status_code == 201
    cid = create_resp.json()["id"]

    get_resp = client.get(f"/memory/conversations/{cid}")
    assert get_resp.status_code == 200
    assert get_resp.json()["conversation_id"] == cid
    assert get_resp.json()["title"] == "API Test Conv"

    del_resp = client.delete(f"/memory/conversations/{cid}")
    assert del_resp.status_code == 204

    missing_resp = client.get(f"/memory/conversations/{cid}")
    assert missing_resp.status_code == 404


def test_chat_and_stream_offline_mode(monkeypatch, client):
    """End-to-end /chat and /chat/stream using OfflineFallbackProvider."""
    from app.core.config import get_settings
    from app.llm.providers import get_llm_provider
    from app.services.chat_service import get_chat_service

    monkeypatch.setenv("MODEL_PROVIDER", "offline")
    monkeypatch.setenv("API_KEY", "")
    get_settings.cache_clear()
    get_llm_provider.cache_clear()
    get_chat_service.cache_clear()

    resp = client.post(
        "/chat",
        json={"message": "What time is it?", "enable_tools": True},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "get_time" in data["tools_used"]
    assert data["response"]

    stream_resp = client.post(
        "/chat/stream",
        json={"message": "What time is it?", "conversation_id": data["conversation_id"], "enable_tools": True},
    )
    assert stream_resp.status_code == 200
    assert stream_resp.headers.get("X-Conversation-Id") == data["conversation_id"]
    assert '"type": "meta"' in stream_resp.text
    assert "data: [DONE]" in stream_resp.text

    # /chat with stream=True should also return SSE stream
    chat_stream_resp = client.post(
        "/chat",
        json={"message": "Hello JARVIS", "stream": True, "enable_tools": False},
    )
    assert chat_stream_resp.status_code == 200
    assert "text/event-stream" in chat_stream_resp.headers.get("content-type", "")
    assert "X-Conversation-Id" in chat_stream_resp.headers
    assert "data: [DONE]" in chat_stream_resp.text

    # Bounds and 404 checks
    assert client.get("/memory/conversations?limit=-1").status_code == 422
    assert client.delete("/memory/conversations/nonexistent-id").status_code == 404

    # ASGI module-level `app` export works for `uvicorn app.api.app:app`
    from app.api.app import app as asgi_app
    assert asgi_app is not None

    get_settings.cache_clear()
    get_llm_provider.cache_clear()
    get_chat_service.cache_clear()
