"""
Tool Loader
-----------
Imports and registers all tools into the registry.
To add a new tool: create the module, import here, register it.
"""

from __future__ import annotations

from app.core.config import get_settings
from app.core.logging import get_logger
from app.tools.base import BaseTool

if True:  # TYPE_CHECKING would hide from runtime
    from app.tools.registry import ToolRegistry

logger = get_logger(__name__)


def load_all_tools(registry: "ToolRegistry") -> None:
    """Load and register all tools."""
    settings = get_settings()

    # ── System tools ──────────────────────────────────────────
    from app.tools.system_tools.get_time import GetTimeTool
    from app.tools.system_tools.list_files import ListFilesTool
    from app.tools.system_tools.read_file import ReadFileTool
    from app.tools.system_tools.write_file import WriteFileTool
    from app.tools.system_tools.run_python import RunPythonTool

    registry.register(GetTimeTool())
    registry.register(ListFilesTool())
    registry.register(ReadFileTool())
    registry.register(WriteFileTool())
    registry.register(RunPythonTool())

    # Shell tool — disabled by default (security risk)
    if settings.enable_shell_tool:
        from app.tools.system_tools.run_shell import RunShellTool
        registry.register(RunShellTool())
        logger.warning("[Loader] Shell tool ENABLED — use with caution!")

    # ── Engineering tools scaffold ────────────────────────────
    try:
        from app.tools.engineering_tools.scaffold import register_engineering_tools
        register_engineering_tools(registry)
    except Exception as exc:
        logger.debug(f"[Loader] Engineering tools not loaded: {exc}")

    logger.info(f"[Loader] Loaded {len(registry)} tools")
