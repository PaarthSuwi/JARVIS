"""
Tests for the memory subsystem.
"""

import pytest
import asyncio
from pathlib import Path


@pytest.fixture(autouse=True)
def clear_memory_cache():
    """Clear singleton caches before each test."""
    from app.memory.service import get_memory_service
    get_memory_service.cache_clear()
    yield


@pytest.mark.asyncio
async def test_create_conversation(temp_db):
    from app.memory.service import MemoryService
    svc = MemoryService()
    cid = await svc.start_conversation(title="Test Conversation")
    assert cid is not None
    assert len(cid) > 0


@pytest.mark.asyncio
async def test_add_and_retrieve_messages(temp_db):
    from app.memory.service import MemoryService
    svc = MemoryService()
    cid = await svc.start_conversation()

    await svc.add_user_message(cid, "Hello JARVIS")
    await svc.add_assistant_message(cid, "Hello! How can I help?")

    messages = await svc.get_messages(cid)
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Hello JARVIS"
    assert messages[1]["role"] == "assistant"


@pytest.mark.asyncio
async def test_short_term_context(temp_db):
    from app.memory.service import MemoryService
    svc = MemoryService()
    cid = await svc.start_conversation()

    await svc.add_user_message(cid, "What is 2+2?")
    await svc.add_assistant_message(cid, "4.")

    context = svc.get_context(cid)
    assert len(context) == 2
    assert context[0]["role"] == "user"


@pytest.mark.asyncio
async def test_list_conversations(temp_db):
    from app.memory.service import MemoryService
    svc = MemoryService()

    cid1 = await svc.start_conversation(title="Conv 1")
    cid2 = await svc.start_conversation(title="Conv 2")

    convs = await svc.list_conversations()
    ids = [c["id"] for c in convs]
    assert cid1 in ids
    assert cid2 in ids


@pytest.mark.asyncio
async def test_preferences(temp_db):
    from app.memory.service import MemoryService
    svc = MemoryService()

    await svc.set_preference("theme", "dark")
    val = await svc.get_preference("theme")
    assert val == "dark"

    # Default value
    missing = await svc.get_preference("nonexistent", default="fallback")
    assert missing == "fallback"


@pytest.mark.asyncio
async def test_delete_conversation(temp_db):
    from app.memory.service import MemoryService
    svc = MemoryService()

    cid = await svc.start_conversation()
    await svc.add_user_message(cid, "Test message")

    await svc.delete_conversation(cid)

    messages = await svc.get_messages(cid)
    assert messages == []


@pytest.mark.asyncio
async def test_ensure_conversation_creates_new(temp_db):
    from app.memory.service import MemoryService
    svc = MemoryService()

    # None creates new
    cid = await svc.ensure_conversation(None)
    assert cid is not None

    # Passing non-existent ID creates new
    cid2 = await svc.ensure_conversation("nonexistent-id-xyz")
    assert cid2 is not None
    assert cid2 != "nonexistent-id-xyz"
