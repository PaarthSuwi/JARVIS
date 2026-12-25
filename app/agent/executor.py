"""
Tool Executor
--------------
Parses tool-call requests from the LLM response and executes them.
Handles argument parsing, error capture, and timing.
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List

from app.core.exceptions import ToolError, ToolNotFoundError
from app.core.logging import get_logger
from app.models.chat import ToolCall, ToolResult
from app.tools.registry import get_tool_registry

logger = get_logger(__name__)


class ToolExecutor:
    """Executes tool calls requested by the LLM."""

    def __init__(self) -> None:
        self._registry = get_tool_registry()

    async def execute_tool_calls(
        self, tool_calls: List[Dict[str, Any]]
    ) -> List[ToolResult]:
        """Execute a batch of tool calls and return results."""
        results: List[ToolResult] = []
        for tc in tool_calls:
            result = await self._execute_single(tc)
            results.append(result)
        return results

    async def _execute_single(self, tc: Dict[str, Any]) -> ToolResult:
        """Execute one tool call dict (OpenAI format)."""
        tc_id = tc.get("id", "unknown")
        func = tc.get("function", {})
        tool_name = func.get("name", "")
        raw_args = func.get("arguments", "{}")

        # Parse JSON arguments
        try:
            args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
        except json.JSONDecodeError as exc:
            logger.error(f"[Executor] Bad JSON args for {tool_name}: {exc}")
            return ToolResult(
                tool_call_id=tc_id,
                tool_name=tool_name,
                result=None,
                error=f"Invalid JSON arguments for '{tool_name}': {exc}",
            )

        if not isinstance(args, dict):
            return ToolResult(
                tool_call_id=tc_id,
                tool_name=tool_name,
                result=None,
                error=f"Invalid arguments for '{tool_name}': expected JSON object.",
            )

        if "self" in args:
            return ToolResult(
                tool_call_id=tc_id,
                tool_name=tool_name,
                result=None,
                error=f"Invalid argument key 'self' for '{tool_name}'.",
            )

        logger.info(f"[Executor] → {tool_name}({args})")
        start = time.perf_counter()

        try:
            tool = self._registry.get(tool_name)
            result = await tool.execute(**args)
            elapsed = (time.perf_counter() - start) * 1000
            logger.info(f"[Executor] ✓ {tool_name} completed in {elapsed:.1f}ms")
            return ToolResult(
                tool_call_id=tc_id,
                tool_name=tool_name,
                result=result,
                execution_time_ms=elapsed,
            )
        except ToolNotFoundError as exc:
            logger.warning(f"[Executor] Tool not found: {tool_name}")
            return ToolResult(
                tool_call_id=tc_id,
                tool_name=tool_name,
                result=None,
                error=str(exc),
            )
        except ToolError as exc:
            logger.error(f"[Executor] ToolError in {tool_name}: {exc}")
            return ToolResult(
                tool_call_id=tc_id,
                tool_name=tool_name,
                result=None,
                error=str(exc),
            )
        except Exception as exc:
            logger.exception(f"[Executor] Unexpected error in {tool_name}: {exc}")
            return ToolResult(
                tool_call_id=tc_id,
                tool_name=tool_name,
                result=None,
                error=f"Unexpected error: {exc}",
            )
