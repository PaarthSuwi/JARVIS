"""Tool: run_shell — Execute a restricted set of shell commands."""

from __future__ import annotations

import asyncio
import shlex
from typing import Any, Dict

from app.core.config import get_settings
from app.core.exceptions import ToolSecurityError
from app.tools.base import BaseTool

TIMEOUT_SECONDS = 10
MAX_OUTPUT_CHARS = 5_000


class RunShellTool(BaseTool):
    name = "run_shell"
    description = (
        "Execute a restricted shell command. "
        "Only pre-approved commands are allowed (configured via ALLOWED_SHELL_COMMANDS)."
    )
    parameters_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "command": {
                "type": "string",
                "description": "Shell command to execute.",
            }
        },
        "required": ["command"],
    }

    async def execute(self, command: str, **kwargs: Any) -> Dict[str, Any]:
        settings = get_settings()
        if not settings.enable_shell_tool:
            raise ToolSecurityError("Shell tool is disabled.")

        # Validate against allowlist
        parts = shlex.split(command)
        if not parts:
            return {"error": "Empty command.", "stdout": "", "stderr": ""}

        base_cmd = parts[0]
        allowed = settings.allowed_shell_commands_list
        if base_cmd not in allowed:
            raise ToolSecurityError(
                f"Command '{base_cmd}' is not in the allowed list: {allowed}"
            )

        proc = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=TIMEOUT_SECONDS
            )
        except asyncio.TimeoutError:
            proc.kill()
            await proc.communicate()
            return {"error": f"Command timed out after {TIMEOUT_SECONDS}s."}

        return {
            "success": proc.returncode == 0,
            "stdout": stdout.decode("utf-8", errors="replace")[:MAX_OUTPUT_CHARS],
            "stderr": stderr.decode("utf-8", errors="replace")[:MAX_OUTPUT_CHARS],
            "return_code": proc.returncode,
        }
