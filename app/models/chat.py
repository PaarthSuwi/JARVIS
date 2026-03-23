"""
Chat / Conversation Pydantic Models
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class Role(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class Message(BaseModel):
    """A single conversation message."""

    model_config = {"use_enum_values": True}

    id: str = Field(default_factory=lambda: str(uuid4()))
    role: Role
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    tool_calls: Optional[List[Dict[str, Any]]] = None
    tool_call_id: Optional[str] = None
    name: Optional[str] = None  # for tool messages


class ChatRequest(BaseModel):
    """Incoming chat request from client."""

    model_config = {
        "json_schema_extra": {
            "example": {
                "message": "What time is it?",
                "conversation_id": None,
                "stream": False,
                "enable_tools": True,
            }
        }
    }

    message: str = Field(..., min_length=1, max_length=32_000)
    conversation_id: Optional[str] = Field(default=None)
    stream: bool = Field(default=False)
    enable_tools: bool = Field(default=True)


class ChatResponse(BaseModel):
    """Response returned to client after processing."""

    model_config = {"use_enum_values": True}

    conversation_id: str
    message_id: str
    response: str
    role: Role = Role.ASSISTANT
    tools_used: List[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    model: str = ""
    finish_reason: Optional[str] = None


class ConversationSummary(BaseModel):
    """Lightweight summary of a stored conversation."""

    id: str
    title: Optional[str]
    message_count: int
    created_at: datetime
    updated_at: datetime


class ToolCall(BaseModel):
    """Represents a single tool invocation inside an agent turn."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    tool_name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)


class ToolResult(BaseModel):
    """Result returned after executing a tool."""

    tool_call_id: str
    tool_name: str
    result: Any
    error: Optional[str] = None
    execution_time_ms: float = 0.0
