"""
Tools API Routes
-----------------
GET  /tools          — list available tools
POST /tools/execute  — execute a specific tool directly
"""

from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.logging import get_logger
from app.models.tools import ToolExecutionRequest, ToolExecutionResponse
from app.tools.registry import ToolRegistry, get_tool_registry

router = APIRouter(prefix="/tools", tags=["tools"])
logger = get_logger(__name__)


@router.get("", summary="List all available tools")
async def list_tools(
    registry: ToolRegistry = Depends(get_tool_registry),
) -> List[Dict[str, Any]]:
    return [
        {
            "name": t.name,
            "description": t.description,
            "parameters": t.parameters_schema,
        }
        for t in registry.list_tools()
    ]


@router.post(
    "/execute",
    response_model=ToolExecutionResponse,
    summary="Execute a tool directly",
)
async def execute_tool(
    request: ToolExecutionRequest,
    registry: ToolRegistry = Depends(get_tool_registry),
) -> ToolExecutionResponse:
    """Execute a tool by name with provided arguments."""
    import time

    start = time.perf_counter()
    try:
        tool = registry.get(request.tool_name)
        result = await tool.execute(**request.arguments)
        elapsed = (time.perf_counter() - start) * 1000
        return ToolExecutionResponse(
            tool_name=request.tool_name,
            success=True,
            result=result,
            execution_time_ms=elapsed,
        )
    except Exception as exc:
        elapsed = (time.perf_counter() - start) * 1000
        logger.error(f"[API/tools] Error executing {request.tool_name}: {exc}")
        return ToolExecutionResponse(
            tool_name=request.tool_name,
            success=False,
            result=None,
            error=str(exc),
            execution_time_ms=elapsed,
        )
