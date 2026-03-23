"""
Chat API Routes
----------------
POST /chat          — standard chat
POST /chat/stream   — streaming chat (SSE)
"""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.core.logging import get_logger
from app.models.chat import ChatRequest, ChatResponse
from app.services.chat_service import ChatService, get_chat_service

router = APIRouter(prefix="/chat", tags=["chat"])
logger = get_logger(__name__)


@router.post(
    "",
    response_model=ChatResponse,
    summary="Send a message to JARVIS",
    description="Process a user message through the agent and return a response.",
)
async def chat(
    request: ChatRequest,
    service: ChatService = Depends(get_chat_service),
) -> ChatResponse:
    """Standard (non-streaming) chat endpoint."""
    try:
        response = await service.handle_message(request)
        return response
    except Exception as exc:
        logger.exception(f"[API/chat] Unhandled error: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {exc}",
        )


@router.post(
    "/stream",
    summary="Stream a response from JARVIS",
    description="Stream response tokens via Server-Sent Events.",
)
async def chat_stream(
    request: ChatRequest,
    service: ChatService = Depends(get_chat_service),
) -> StreamingResponse:
    """Streaming chat endpoint — returns SSE stream."""
    logger.info(f"[API/stream] Streaming for conv={request.conversation_id}")

    async def token_generator():
        try:
            async for token in service.stream_response(
                message=request.message,
                conversation_id=request.conversation_id,
            ):
                yield f"data: {json.dumps({'token': token})}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as exc:
            logger.exception(f"[API/stream] Error: {exc}")
            yield f"data: {json.dumps({'error': str(exc)})}\n\n"

    return StreamingResponse(
        token_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
