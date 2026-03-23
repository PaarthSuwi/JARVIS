"""
Tests for the tool framework and individual tools.
"""

import os
import pytest
import asyncio
from pathlib import Path


# ── Tool registry tests ───────────────────────────────────────

def test_registry_loads():
    """Registry should load with all core tools."""
    from app.tools.registry import get_tool_registry
    get_tool_registry.cache_clear()
    registry = get_tool_registry()
    assert len(registry) >= 5
    assert "get_time" in registry
    assert "list_files" in registry
    assert "read_file" in registry
    assert "write_file" in registry
    assert "run_python" in registry


def test_registry_get_unknown_raises():
    from app.core.exceptions import ToolNotFoundError
    from app.tools.registry import get_tool_registry
    registry = get_tool_registry()
    with pytest.raises(ToolNotFoundError):
        registry.get("nonexistent_tool_xyz")


def test_registry_to_openai_tools():
    from app.tools.registry import get_tool_registry
    registry = get_tool_registry()
    tools = registry.to_openai_tools()
    assert isinstance(tools, list)
    assert len(tools) >= 5
    for t in tools:
        assert t["type"] == "function"
        assert "function" in t
        assert "name" in t["function"]


# ── get_time tool ─────────────────────────────────────────────

@pytest.mark.asyncio
async def test_get_time():
    from app.tools.system_tools.get_time import GetTimeTool
    tool = GetTimeTool()
    result = await tool.execute()
    assert "datetime" in result
    assert "date" in result
    assert "day_of_week" in result


# ── run_python tool ───────────────────────────────────────────

@pytest.mark.asyncio
async def test_run_python_simple():
    from app.tools.system_tools.run_python import RunPythonTool
    tool = RunPythonTool()
    result = await tool.execute(code="print('hello world')")
    assert result["success"] is True
    assert "hello world" in result["stdout"]


@pytest.mark.asyncio
async def test_run_python_error():
    from app.tools.system_tools.run_python import RunPythonTool
    tool = RunPythonTool()
    result = await tool.execute(code="raise ValueError('test error')")
    assert result["success"] is False
    assert "ValueError" in result["stderr"]


@pytest.mark.asyncio
async def test_run_python_math():
    from app.tools.system_tools.run_python import RunPythonTool
    tool = RunPythonTool()
    result = await tool.execute(code="print(2 ** 10)")
    assert result["success"] is True
    assert "1024" in result["stdout"]


# ── file tools ────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_write_and_read_file(temp_workspace):
    from app.tools.system_tools.write_file import WriteFileTool
    from app.tools.system_tools.read_file import ReadFileTool

    write_tool = WriteFileTool()
    read_tool = ReadFileTool()

    # Write
    write_result = await write_tool.execute(
        path="test_file.txt", content="Hello JARVIS!"
    )
    assert write_result["success"] is True

    # Read
    read_result = await read_tool.execute(path="test_file.txt")
    assert read_result["content"] == "Hello JARVIS!"


@pytest.mark.asyncio
async def test_list_files(temp_workspace):
    from app.tools.system_tools.list_files import ListFilesTool
    from app.tools.system_tools.write_file import WriteFileTool

    # Create a file first
    write = WriteFileTool()
    await write.execute(path="list_test.txt", content="test")

    ls = ListFilesTool()
    result = await ls.execute()
    assert result["count"] >= 1
    names = [f["name"] for f in result["files"]]
    assert "list_test.txt" in names


@pytest.mark.asyncio
async def test_file_security_escape(temp_workspace):
    from app.core.exceptions import ToolSecurityError
    from app.tools.system_tools.read_file import ReadFileTool

    tool = ReadFileTool()
    with pytest.raises(ToolSecurityError):
        await tool.execute(path="../../etc/passwd")
