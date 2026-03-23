"""
Tool Registry
--------------
Central registry where all tools are registered.
The agent queries this registry to discover available tools.
Add a tool: create it, import it, call registry.register(MyTool()).
"""

from __future__ import annotations

from functools import lru_cache
from typing import Dict, List, Optional

from app.core.exceptions import ToolNotFoundError
from app.core.logging import get_logger
from app.tools.base import BaseTool

logger = get_logger(__name__)


class ToolRegistry:
    """Singleton registry for all available tools."""

    def __init__(self) -> None:
        self._tools: Dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        """Register a tool instance."""
        if tool.name in self._tools:
            logger.warning(f"[Registry] Overwriting existing tool: {tool.name}")
        self._tools[tool.name] = tool
        logger.debug(f"[Registry] Registered tool: {tool.name}")

    def get(self, name: str) -> BaseTool:
        """Return tool by name. Raises ToolNotFoundError if missing."""
        if name not in self._tools:
            raise ToolNotFoundError(
                f"Tool '{name}' not found. Available: {self.list_names()}"
            )
        return self._tools[name]

    def list_tools(self) -> List[BaseTool]:
        return list(self._tools.values())

    def list_names(self) -> List[str]:
        return list(self._tools.keys())

    def to_openai_tools(self) -> List[Dict]:
        """Return all tools in OpenAI tool-call format."""
        return [t.to_openai_tool() for t in self._tools.values()]

    def __len__(self) -> int:
        return len(self._tools)

    def __contains__(self, name: str) -> bool:
        return name in self._tools


@lru_cache(maxsize=1)
def get_tool_registry() -> ToolRegistry:
    """Return initialised singleton registry with all tools loaded."""
    from app.tools.loader import load_all_tools

    registry = ToolRegistry()
    load_all_tools(registry)
    logger.info(f"[Registry] {len(registry)} tools loaded: {registry.list_names()}")
    return registry
