"""Tool: write_file — Write content to a file in workspace."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from app.core.config import get_settings
from app.core.exceptions import ToolSecurityError
from app.tools.base import BaseTool


class WriteFileTool(BaseTool):
    name = "write_file"
    description = (
        "Write text content to a file within the workspace. "
        "Creates parent directories as needed. "
        "Cannot write outside the workspace."
    )
    parameters_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Relative path for the file within workspace.",
            },
            "content": {
                "type": "string",
                "description": "Text content to write to the file.",
            },
            "append": {
                "type": "boolean",
                "description": "If true, append to existing file. Default: false (overwrite).",
            },
        },
        "required": ["path", "content"],
    }

    def _safe_path(self, relative: str) -> Path:
        workspace = get_settings().workspace_root_resolved
        target = (workspace / relative).resolve()
        if not str(target).startswith(str(workspace)):
            raise ToolSecurityError(
                f"Path '{relative}' is outside the allowed workspace."
            )
        return target

    async def execute(
        self, path: str, content: str, append: bool = False, **kwargs: Any
    ) -> Dict[str, Any]:
        target = self._safe_path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        mode = "a" if append else "w"
        target.write_text(content, encoding="utf-8") if mode == "w" else \
            target.open("a", encoding="utf-8").write(content)
        return {
            "path": path,
            "bytes_written": len(content.encode("utf-8")),
            "mode": "append" if append else "overwrite",
            "success": True,
        }
