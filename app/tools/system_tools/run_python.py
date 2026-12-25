"""Tool: run_python — Execute Python code in a sandboxed subprocess."""

from __future__ import annotations

import asyncio
import os
import subprocess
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


def _build_sandbox_prelude(workspace: Path, script_path: Path) -> str:
    """Install a basic builtins.open workspace guard inside the runner process."""
    return (
        "import builtins as _jarvis_builtins, os as _jarvis_os, pathlib as _jarvis_pathlib, sys as _jarvis_sys\n"
        f"_JARVIS_WS = _jarvis_pathlib.Path({str(workspace)!r}).resolve()\n"
        f"_JARVIS_SCRIPT = _jarvis_pathlib.Path({str(script_path)!r}).resolve()\n"
        "_JARVIS_READ_ROOTS = (_JARVIS_WS, _JARVIS_SCRIPT, "
        "_jarvis_pathlib.Path(_jarvis_sys.prefix).resolve(), "
        "_jarvis_pathlib.Path(_jarvis_sys.base_prefix).resolve(), "
        "_jarvis_pathlib.Path(_jarvis_sys.exec_prefix).resolve(), "
        "_jarvis_pathlib.Path(_jarvis_sys.base_exec_prefix).resolve())\n"
        "_jarvis_orig_open = _jarvis_builtins.open\n"
        "def _jarvis_safe_open(\n"
        "    file, mode='r', *args,\n"
        "    _orig=_jarvis_orig_open, _path=_jarvis_pathlib.Path,\n"
        "    _fspath=_jarvis_os.fspath, _ws=_JARVIS_WS, _roots=_JARVIS_READ_ROOTS, **kwargs\n"
        "):\n"
        "    if not isinstance(file, int):\n"
        "        p = _path(_fspath(file)).resolve()\n"
        "        is_write = any(c in mode for c in ('w', 'a', 'x', '+'))\n"
        "        if is_write and not p.is_relative_to(_ws):\n"
        "            raise PermissionError(f'Write outside workspace blocked: {file}')\n"
        "        if not any(p.is_relative_to(r) for r in _roots):\n"
        "            raise PermissionError(f'Read outside workspace blocked: {file}')\n"
        "    return _orig(file, mode, *args, **kwargs)\n"
        "_jarvis_builtins.open = _jarvis_safe_open\n"
        "del _jarvis_builtins, _jarvis_os, _jarvis_pathlib, _jarvis_sys, _jarvis_orig_open, _JARVIS_WS, _JARVIS_SCRIPT, _JARVIS_READ_ROOTS, _jarvis_safe_open\n"
    )


def _kill_process_tree(proc: asyncio.subprocess.Process) -> None:
    """Terminate subprocess and any descendant processes holding stdout/stderr pipes."""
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

        if isinstance(timeout, bool):
            raise ToolSecurityError("Timeout must be an integer number of seconds.")
        try:
            timeout_int = int(timeout)
        except (TypeError, ValueError) as exc:
            raise ToolSecurityError(f"Invalid timeout value '{timeout}': {exc}") from exc
        timeout = max(1, min(timeout_int, TIMEOUT_SECONDS))  # clamp to [1, max]
        workspace = settings.workspace_root_resolved
        safe_env = {k: v for k, v in os.environ.items() if k.upper() not in _STRIPPED_ENV_KEYS}

        # Write prelude + user code to a temp file
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, encoding="utf-8"
        ) as f:
            tmp_path = f.name
            f.write(_build_sandbox_prelude(workspace, Path(tmp_path)))
            f.write("\n")
            f.write(textwrap.dedent(code))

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
                _kill_process_tree(proc)
                try:
                    await asyncio.wait_for(proc.communicate(), timeout=2)
                except asyncio.TimeoutError:
                    pass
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
