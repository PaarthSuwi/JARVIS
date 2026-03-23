"""Tool: read_file — Read file contents from workspace."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from app.core.config import get_settings
from app.core.exceptions import ToolSecurityError
from app.tools.base import BaseTool

MAX_FILE_SIZE = 100_000  # 100 KB safety limit


class ReadFileTool(BaseTool):
    name = "read_file"
    description = (
        "Read the contents of a file within the workspace. "
        "Cannot read files outside the workspace directory."
    )
    parameters_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Relative path to file within workspace.",
            },
            "encoding": {
                "type": "string",
                "description": "File encoding. Default: utf-8.",
            },
        },
        "required": ["path"],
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
        self, path: str, encoding: str = "utf-8", **kwargs: Any
    ) -> Dict[str, Any]:
        target = self._safe_path(path)
        if not target.exists():
            return {"error": f"File '{path}' not found.", "content": None}
        if not target.is_file():
            return {"error": f"'{path}' is not a file.", "content": None}

        size = target.stat().st_size
        if size > MAX_FILE_SIZE:
            return {
                "error": f"File too large ({size} bytes). Max: {MAX_FILE_SIZE}.",
                "content": None,
            }

        try:
            content = target.read_text(encoding=encoding)
            return {
                "path": path,
                "content": content,
                "size": size,
                "encoding": encoding,
            }
        except UnicodeDecodeError:
            return {
                "error": "Cannot decode file as text (binary file?).",
                "content": None,
            }
