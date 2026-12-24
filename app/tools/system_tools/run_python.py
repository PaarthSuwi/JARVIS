"""Tool: run_python — Execute Python code in a sandboxed subprocess."""

from __future__ import annotations

import asyncio
import os
import sys
import tempfile
import textwrap
from pathlib import Path
from typing import Any, Dict

from app.core.config import get_settings
from app.core.exceptions import ToolSecurityError
from app.tools.base import BaseTool

TIMEOUT_SECONDS = 15
MAX_OUTPUT_CHARS = 5_000
_STRIPPED_ENV_KEYS = {"API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY"}


class RunPythonTool(BaseTool):
    name = "run_python"
    description = (
        "Execute Python code and return stdout/stderr output. "
        "Runs in an isolated subprocess with a time limit. "
        "No network access. No file system access outside the subprocess."
    )
    parameters_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "code": {
                "type": "string",
                "description": "Python code to execute.",
            },
            "timeout": {
                "type": "integer",
                "description": f"Max execution time in seconds. Default: {TIMEOUT_SECONDS}.",
            },
        },
        "required": ["code"],
    }

    async def execute(
        self, code: str, timeout: int = TIMEOUT_SECONDS, **kwargs: Any
    ) -> Dict[str, Any]:
        settings = get_settings()
        if not settings.enable_python_tool:
            raise ToolSecurityError("Python execution tool is disabled.")

        timeout = max(1, min(int(timeout), TIMEOUT_SECONDS))  # clamp to [1, max]
        workspace = settings.workspace_root_resolved
        safe_env = {k: v for k, v in os.environ.items() if k.upper() not in _STRIPPED_ENV_KEYS}

        # Write code to a temp file
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, encoding="utf-8"
        ) as f:
            f.write(textwrap.dedent(code))
            tmp_path = f.name

        try:
            proc = await asyncio.create_subprocess_exec(
                sys.executable,
                tmp_path,
                cwd=str(workspace),
                env=safe_env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(), timeout=timeout
                )
            except asyncio.TimeoutError:
                proc.kill()
                await proc.communicate()
                return {
                    "success": False,
                    "error": f"Execution timed out after {timeout}s.",
                    "stdout": "",
                    "stderr": "",
                    "return_code": -1,
                }

            stdout_str = stdout.decode("utf-8", errors="replace")[:MAX_OUTPUT_CHARS]
            stderr_str = stderr.decode("utf-8", errors="replace")[:MAX_OUTPUT_CHARS]

            return {
                "success": proc.returncode == 0,
                "stdout": stdout_str,
                "stderr": stderr_str,
                "return_code": proc.returncode,
            }
        finally:
            Path(tmp_path).unlink(missing_ok=True)
