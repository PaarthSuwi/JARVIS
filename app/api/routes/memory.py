"""
Memory API Routes
------------------
GET    /memory/conversations         — list conversations
POST   /memory/conversations         — create a new conversation
GET    /memory/conversations/{id}    — get conversation with messages
DELETE /memory/conversations/{id}    — delete conversation
GET    /memory/preferences           — get all preferences
POST   /memory/preferences           — set preference
POST   /memory/search                — semantic search (if vector enabled)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.core.logging import get_logger
from app.memory.service import MemoryService, get_memory_service

router = APIRouter(prefix="/memory", tags=["memory"])
logger = get_logger(__name__)


class CreateConversationRequest(BaseModel):
    title: Optional[str] = None


class PreferenceRequest(BaseModel):
    key: str
    value: Any


class SearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=5, ge=1, le=50)


@router.get("/conversations", summary="List all conversations")
async def list_conversations(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    memory: MemoryService = Depends(get_memory_service),
) -> List[Dict[str, Any]]:
    return await memory.list_conversations(limit=limit, offset=offset)


@router.post(
    "/conversations",
    summary="Create a new conversation",
    status_code=status.HTTP_201_CREATED,
)
async def create_conversation(
    req: Optional[CreateConversationRequest] = Body(default=None),
    memory: MemoryService = Depends(get_memory_service),
) -> Dict[str, Any]:
    title = req.title if req else None
    cid = await memory.start_conversation(title=title)
    return {"id": cid, "title": title}


@router.get("/conversations/{conversation_id}", summary="Get conversation with messages")
async def get_conversation(
    conversation_id: str,
    memory: MemoryService = Depends(get_memory_service),
) -> Dict[str, Any]:
    conv = await memory.get_conversation(conversation_id)
    if conv is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conversation '{conversation_id}' not found.",
        )
    messages = await memory.get_messages(conversation_id)
    return {"conversation_id": conversation_id, "title": conv.get("title"), "messages": messages}


@router.delete(
    "/conversations/{conversation_id}",
    summary="Delete a conversation",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_conversation(
    conversation_id: str,
    memory: MemoryService = Depends(get_memory_service),
) -> None:
    deleted = await memory.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conversation '{conversation_id}' not found.",
        )


@router.get("/preferences", summary="Get all user preferences")
async def get_preferences(
    memory: MemoryService = Depends(get_memory_service),
) -> Dict[str, Any]:
    return await memory.get_all_preferences()


@router.post("/preferences", summary="Set a user preference")
async def set_preference(
    req: PreferenceRequest,
    memory: MemoryService = Depends(get_memory_service),
) -> Dict[str, str]:
    await memory.set_preference(req.key, req.value)
    return {"status": "ok", "key": req.key}


@router.post("/search", summary="Semantic search (requires vector memory)")
async def semantic_search(
    query: Optional[str] = Query(default=None),
    top_k: int = Query(default=5, ge=1, le=50),
    req: Optional[SearchRequest] = Body(default=None),
    memory: MemoryService = Depends(get_memory_service),
) -> Dict[str, Any]:
    search_query = req.query if req else (query or "")
    search_k = req.top_k if req else top_k
    if not search_query:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Query string is required.",
        )
    results = await memory.semantic_search(search_query, top_k=search_k)
    return {"query": search_query, "results": results}
