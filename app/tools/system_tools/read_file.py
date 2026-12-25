"""Tool: read_file — Read file contents from workspace."""

from __future__ import annotations

from typing import Any, Dict

from app.tools.base import BaseTool, resolve_workspace_path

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

    async def execute(
        self, path: str, encoding: str = "utf-8", **kwargs: Any
    ) -> Dict[str, Any]:
        if not path or not path.strip():
            return {"error": "File path cannot be empty.", "content": None}
        target = resolve_workspace_path(path)
        if not target.exists():
            return {"error": f"File '{path}' not found.", "content": None}
        if not target.is_file():
            return {"error": f"'{path}' is not a file.", "content": None}

        try:
            size = target.stat().st_size
        except OSError as exc:
            return {"error": f"Cannot stat file '{path}': {exc}", "content": None}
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
        except LookupError:
            return {
                "error": f"Unknown text encoding: '{encoding}'.",
                "content": None,
            }
        except UnicodeDecodeError:
            return {
                "error": "Cannot decode file as text (binary file?).",
                "content": None,
            }
        except OSError as exc:
            return {"error": f"Failed to read file '{path}': {exc}", "content": None}
