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
