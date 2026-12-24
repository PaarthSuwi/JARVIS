"""
Base Tool Class
----------------
Every tool must inherit BaseTool and implement execute().
Tools are self-describing — they carry their own schema.
"""

from __future__ import annotations

import abc
from pathlib import Path
from typing import Any, Dict

from app.core.config import get_settings
from app.core.exceptions import ToolSecurityError
from app.models.tools import ToolSchema


def resolve_workspace_path(relative: str = "") -> Path:
    """Resolve a relative path inside the configured workspace root.

    Raises ToolSecurityError on null bytes or any traversal outside workspace.
    """
    if "\x00" in relative:
        raise ToolSecurityError("Invalid null byte in path.")
    workspace = get_settings().workspace_root_resolved
    target = (workspace / relative).resolve()
    if not target.is_relative_to(workspace):
        raise ToolSecurityError(
            f"Path '{relative}' is outside the allowed workspace."
        )
    return target


class BaseTool(abc.ABC):
    """Abstract base for all JARVIS tools."""

    # ── Must override ─────────────────────────────────────────

    @property
    @abc.abstractmethod
    def name(self) -> str:
        """Unique tool identifier (snake_case)."""

    @property
    @abc.abstractmethod
    def description(self) -> str:
        """Human-readable description used in LLM tool schema."""

    @property
    @abc.abstractmethod
    def parameters_schema(self) -> Dict[str, Any]:
        """JSON Schema for tool parameters (OpenAI format)."""

    @abc.abstractmethod
    async def execute(self, **kwargs: Any) -> Any:
        """Execute the tool with provided arguments.

        Must return a JSON-serialisable value.
        Raise ToolError subclasses on failure.
        """

    # ── Helpers ───────────────────────────────────────────────

    def to_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=self.parameters_schema,
        )

    def to_openai_tool(self) -> Dict[str, Any]:
        return self.to_schema().to_openai_tool()

    def __repr__(self) -> str:
        return f"<Tool name={self.name}>"
