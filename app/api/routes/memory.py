"""
Memory API Routes
------------------
GET  /memory/conversations         — list conversations
GET  /memory/conversations/{id}    — get conversation with messages
DELETE /memory/conversations/{id}  — delete conversation
GET  /memory/preferences           — get all preferences
POST /memory/preferences           — set preference
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.core.logging import get_logger
from app.memory.service import MemoryService, get_memory_service

router = APIRouter(prefix="/memory", tags=["memory"])
logger = get_logger(__name__)


class PreferenceRequest(BaseModel):
    key: str
    value: Any


@router.get("/conversations", summary="List all conversations")
async def list_conversations(
    limit: int = 50,
    offset: int = 0,
    memory: MemoryService = Depends(get_memory_service),
) -> List[Dict[str, Any]]:
    return await memory.list_conversations(limit=limit, offset=offset)


@router.get("/conversations/{conversation_id}", summary="Get conversation with messages")
async def get_conversation(
    conversation_id: str,
    memory: MemoryService = Depends(get_memory_service),
) -> Dict[str, Any]:
    messages = await memory.get_messages(conversation_id)
    if messages is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conversation '{conversation_id}' not found.",
        )
    return {"conversation_id": conversation_id, "messages": messages}


@router.delete(
    "/conversations/{conversation_id}",
    summary="Delete a conversation",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_conversation(
    conversation_id: str,
    memory: MemoryService = Depends(get_memory_service),
) -> None:
    await memory.delete_conversation(conversation_id)


@router.get("/preferences", summary="Get all user preferences")
async def get_preferences(
    memory: MemoryService = Depends(get_memory_service),
) -> Dict[str, Any]:
    from app.memory.long_term import LongTermMemory

    ltm = LongTermMemory()
    return await ltm.get_all_preferences()


@router.post("/preferences", summary="Set a user preference")
async def set_preference(
    req: PreferenceRequest,
    memory: MemoryService = Depends(get_memory_service),
) -> Dict[str, str]:
    await memory.set_preference(req.key, req.value)
    return {"status": "ok", "key": req.key}


@router.post("/search", summary="Semantic search (requires vector memory)")
async def semantic_search(
    query: str,
    top_k: int = 5,
    memory: MemoryService = Depends(get_memory_service),
) -> Dict[str, Any]:
    results = await memory.semantic_search(query, top_k=top_k)
    return {"query": query, "results": results}
