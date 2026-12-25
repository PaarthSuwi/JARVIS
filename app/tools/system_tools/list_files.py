"""Tool: list_files — List files in the workspace directory."""

from __future__ import annotations

from typing import Any, Dict, List

from app.core.config import get_settings
from app.tools.base import BaseTool, resolve_workspace_path


class ListFilesTool(BaseTool):
    name = "list_files"
    description = (
        "List files and directories in a given path within the workspace. "
        "Cannot access paths outside the workspace."
    )
    parameters_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Relative path within the workspace to list. Defaults to root workspace.",
            },
            "recursive": {
                "type": "boolean",
                "description": "List files recursively. Default false.",
            },
        },
        "required": [],
    }

    async def execute(
        self, path: str = "", recursive: bool = False, **kwargs: Any
    ) -> Dict[str, Any]:
        target = resolve_workspace_path(path)
        if not target.exists():
            return {"error": f"Path '{path}' does not exist.", "files": []}
        if not target.is_dir():
            return {"error": f"Path '{path}' is not a directory.", "files": []}

        workspace = get_settings().workspace_root_resolved
        entries: List[Dict[str, Any]] = []
        iterator = sorted(target.rglob("*")) if recursive else sorted(target.iterdir())
        for item in iterator:
            try:
                resolved = item.resolve()
            except OSError:
                continue
            if not resolved.is_relative_to(workspace):
                continue
            try:
                is_file = item.is_file()
                size = item.stat().st_size if is_file else None
            except OSError:
                continue
            entries.append(
                {
                    "name": item.name,
                    "path": str(item.relative_to(workspace)),
                    "type": "file" if is_file else "directory",
                    "size": size,
                }
            )

        return {
            "path": path or "/",
            "count": len(entries),
            "files": entries,
        }
