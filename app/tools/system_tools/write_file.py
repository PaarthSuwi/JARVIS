"""Tool: write_file — Write content to a file in workspace."""

from __future__ import annotations

from typing import Any, Dict

from app.core.exceptions import ToolError, ToolSecurityError
from app.tools.base import BaseTool, resolve_workspace_path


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

    async def execute(
        self, path: str, content: str, append: bool = False, **kwargs: Any
    ) -> Dict[str, Any]:
        if not path or not path.strip():
            raise ToolSecurityError("File path cannot be empty.")
        target = resolve_workspace_path(path)
        if target.exists() and target.is_dir():
            raise ToolSecurityError(f"Path '{path}' is a directory.")
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            if append:
                with target.open("a", encoding="utf-8") as f:
                    f.write(content)
            else:
                target.write_text(content, encoding="utf-8")
        except OSError as exc:
            raise ToolError(f"Failed to write file '{path}': {exc}") from exc
        return {
            "path": path,
            "bytes_written": len(content.encode("utf-8")),
            "mode": "append" if append else "overwrite",
            "success": True,
        }
