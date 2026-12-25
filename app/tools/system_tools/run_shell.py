"""Tool: run_shell — Execute a restricted set of shell commands."""

from __future__ import annotations

import asyncio
import re
import shlex
import subprocess
import sys
from typing import Any, Dict

from app.core.config import get_settings
from app.core.exceptions import ToolSecurityError
from app.tools.base import BaseTool

TIMEOUT_SECONDS = 10
MAX_OUTPUT_CHARS = 5_000
_DISALLOWED_SHELL_PATTERN = re.compile(r"(&&|\|\||[;|`><\r\n]|\$\()")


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

        if _DISALLOWED_SHELL_PATTERN.search(command):
            raise ToolSecurityError(
                "Shell control operators and redirections are not permitted."
            )

        # Validate against allowlist
        try:
            parts = shlex.split(command)
        except ValueError as exc:
            raise ToolSecurityError(f"Invalid command syntax: {exc}") from exc

        if not parts:
            return {"error": "Empty command.", "stdout": "", "stderr": ""}

        base_cmd = parts[0]
        allowed = settings.allowed_shell_commands_list
        if base_cmd not in allowed:
            raise ToolSecurityError(
                f"Command '{base_cmd}' is not in the allowed list: {allowed}"
            )

        workspace = settings.workspace_root_resolved
        try:
            proc = await asyncio.create_subprocess_exec(
                *parts,
                cwd=str(workspace),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except FileNotFoundError:
            return {
                "success": False,
                "error": f"Executable '{base_cmd}' not found on system.",
                "stdout": "",
                "stderr": "",
                "return_code": -1,
            }
        except OSError as exc:
            return {
                "success": False,
                "error": f"Failed to execute command '{base_cmd}': {exc}",
                "stdout": "",
                "stderr": "",
                "return_code": -1,
            }
        try:
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=TIMEOUT_SECONDS
            )
        except asyncio.TimeoutError:
            if sys.platform == "win32" and proc.pid:
                subprocess.run(
                    ["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )
            try:
                proc.kill()
            except ProcessLookupError:
                pass
            try:
                await asyncio.wait_for(proc.communicate(), timeout=2)
            except asyncio.TimeoutError:
                pass
            return {
                "success": False,
                "error": f"Command timed out after {TIMEOUT_SECONDS}s.",
                "stdout": "",
                "stderr": "",
                "return_code": -1,
            }

        return {
            "success": proc.returncode == 0,
            "stdout": stdout.decode("utf-8", errors="replace")[:MAX_OUTPUT_CHARS],
            "stderr": stderr.decode("utf-8", errors="replace")[:MAX_OUTPUT_CHARS],
            "return_code": proc.returncode,
        }
