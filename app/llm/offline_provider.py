"""
Offline Fallback LLM Provider
-----------------------------
Deterministic, zero-cost local provider used when no API key is configured
or when MODEL_PROVIDER is set to 'offline' / 'local' / 'fallback'.

Supports:
  - Conversational replies and capability overview
  - Tool-calling intents (get_time, list_files, read_file, write_file, run_python)
  - Summarizing tool execution outputs back into natural language
  - Token-by-token async streaming for SSE endpoints
"""

from __future__ import annotations

import asyncio
import json
import re
from typing import Any, AsyncIterator, Dict, List, Optional, Set
from uuid import uuid4

from app.core.logging import get_logger
from app.llm.base import BaseLLMProvider

logger = get_logger(__name__)


class OfflineFallbackProvider(BaseLLMProvider):
    """Zero-cost deterministic local provider for offline operation."""

    def __init__(self, model: str = "jarvis-offline") -> None:
        self._model = model or "jarvis-offline"
        logger.info(f"OfflineFallbackProvider initialised — model={self._model}")

    @property
    def model_name(self) -> str:
        return self._model

    def _available_tool_names(self, tools: Optional[List[Dict[str, Any]]]) -> Set[str]:
        if not tools:
            return set()
        names: Set[str] = set()
        for tool in tools:
            fn = tool.get("function", {})
            name = fn.get("name")
            if name:
                names.add(name)
        return names

    def _last_user_message(self, messages: List[Dict[str, Any]]) -> str:
        for msg in reversed(messages):
            if msg.get("role") == "user":
                return str(msg.get("content") or "")
        return ""

    def _trailing_tool_messages(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        tool_msgs: List[Dict[str, Any]] = []
        for msg in reversed(messages):
            if msg.get("role") == "tool":
                tool_msgs.append(msg)
            else:
                break
        tool_msgs.reverse()
        return tool_msgs

    def _detect_tool_call(
        self, user_text: str, available_tools: Set[str]
    ) -> Optional[Dict[str, Any]]:
        lower = user_text.lower().strip()

        # 1. Time / date
        if "get_time" in available_tools and re.search(
            r"\b(what time|current time|time is it|what date|today'?s date|day of week|what day)\b",
            lower,
        ):
            return self._build_tool_call("get_time", {})

        # 2. List files
        if "list_files" in available_tools and re.search(
            r"\b(list files|list my files|show files|files in workspace|what files)\b",
            lower,
        ):
            return self._build_tool_call("list_files", {"path": ""})

        # 3. Read file: "read file <path>"
        if "read_file" in available_tools:
            m = re.match(r"^(?:please\s+)?read\s+(?:the\s+)?file\s+([^\s]+)\s*$", user_text.strip(), re.I)
            if m:
                return self._build_tool_call("read_file", {"path": m.group(1).strip("'\"")})

        # 4. Write file: "write file <path> with <content>" or "write file <path>: <content>"
        if "write_file" in available_tools:
            m = re.match(
                r"^(?:please\s+)?write\s+(?:to\s+)?file\s+([^\s:]+)(?:\s+with|\s*:)\s+(.+)$",
                user_text.strip(),
                re.I | re.S,
            )
            if m:
                return self._build_tool_call(
                    "write_file",
                    {"path": m.group(1).strip("'\""), "content": m.group(2)},
                )

        # 5. Run python: "run python: <code>" or "python: <code>"
        if "run_python" in available_tools:
            m = re.match(r"^(?:run\s+)?python\s*:\s*(.+)$", user_text.strip(), re.I | re.S)
            if m:
                return self._build_tool_call("run_python", {"code": m.group(1).strip()})

        return None

    @staticmethod
    def _build_tool_call(name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": f"offline_call_{uuid4().hex[:12]}",
            "type": "function",
            "function": {
                "name": name,
                "arguments": json.dumps(arguments),
            },
        }

    def _format_tool_results(self, tool_messages: List[Dict[str, Any]]) -> str:
        parts: List[str] = []
        for msg in tool_messages:
            name = msg.get("name", "tool")
            raw = str(msg.get("content") or "")
            try:
                data = json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                parts.append(f"[{name}] {raw}")
                continue

            if isinstance(data, dict) and data.get("error"):
                parts.append(f"{name} reported an error: {data['error']}")
                continue

            if name == "get_time" and isinstance(data, dict):
                parts.append(
                    f"Current time is {data.get('time')} ({data.get('timezone', 'UTC')}) "
                    f"on {data.get('day_of_week')}, {data.get('date')}."
                )
            elif name == "list_files" and isinstance(data, dict):
                files = data.get("files", [])
                if not files:
                    parts.append("Your workspace is currently empty.")
                else:
                    names = ", ".join(f.get("path", f.get("name", "?")) for f in files)
                    parts.append(f"Workspace files ({data.get('count', len(files))}): {names}")
            elif name == "read_file" and isinstance(data, dict):
                parts.append(f"Contents of `{data.get('path')}`:\n{data.get('content', '')}")
            elif name == "write_file" and isinstance(data, dict):
                parts.append(
                    f"Wrote {data.get('bytes_written', 0)} bytes to `{data.get('path')}` "
                    f"({data.get('mode', 'overwrite')})."
                )
            elif name == "run_python" and isinstance(data, dict):
                stdout = (data.get("stdout") or "").strip()
                stderr = (data.get("stderr") or "").strip()
                if data.get("success"):
                    parts.append(f"Python output:\n{stdout}" if stdout else "Python code executed with no output.")
                else:
                    parts.append(f"Python error (exit {data.get('return_code')}):\n{stderr or stdout}")
            else:
                parts.append(f"[{name}] {json.dumps(data, indent=2)}")

        return "\n\n".join(parts) if parts else "Tool execution completed."

    def _generate_direct_reply(self, user_text: str, available_tools: Set[str]) -> str:
        clean = user_text.strip()
        lower = clean.lower()

        if re.match(r"^(hi|hello|hey|greetings|good\s+(morning|afternoon|evening))\b", lower):
            return (
                "Hello. JARVIS is online in local offline mode (no external API key required). "
                "Ask for the time, workspace files, or configure `MODEL_PROVIDER` and `API_KEY` "
                "(or Ollama `BASE_URL`) for full LLM inference."
            )

        if re.search(r"\b(help|capabilities|what can you do|commands)\b", lower):
            tool_list = ", ".join(sorted(available_tools)) if available_tools else "disabled for this request"
            return (
                f"JARVIS is running in local offline mode. Available tools: {tool_list}. "
                "Try asking 'What time is it?', 'List my files', 'read file <path>', "
                "'write file <path> with <text>', or 'python: print(2 + 2)'."
            )

        if re.search(r"\b(status|health|model|provider)\b", lower):
            return (
                f"System nominal. Active provider: offline fallback (`{self._model}`). "
                "Configure OpenAI, Gemini (`MODEL_PROVIDER=google`), or Ollama (`MODEL_PROVIDER=ollama`) in `.env`."
            )

        return (
            f"[Offline Mode | {self._model}] Received: \"{clean}\". "
            "No external LLM API key is configured, so responses are handled locally. "
            "Use tool commands like 'What time is it?' or 'List my files', or configure a BYOK provider in `.env`."
        )

    async def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        stream: bool = False,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        tool_messages = self._trailing_tool_messages(messages)
        if tool_messages:
            reply = self._format_tool_results(tool_messages)
            return {
                "content": reply,
                "role": "assistant",
                "tool_calls": None,
                "finish_reason": "stop",
                "model": self._model,
                "usage": {"prompt_tokens": 0, "completion_tokens": 0},
            }

        user_text = self._last_user_message(messages)
        available_tools = self._available_tool_names(tools)
        tool_call = self._detect_tool_call(user_text, available_tools)

        if tool_call is not None:
            return {
                "content": "",
                "role": "assistant",
                "tool_calls": [tool_call],
                "finish_reason": "tool_calls",
                "model": self._model,
                "usage": {"prompt_tokens": 0, "completion_tokens": 0},
            }

        reply = self._generate_direct_reply(user_text, available_tools)
        return {
            "content": reply,
            "role": "assistant",
            "tool_calls": None,
            "finish_reason": "stop",
            "model": self._model,
            "usage": {"prompt_tokens": 0, "completion_tokens": 0},
        }

    async def stream_chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> AsyncIterator[str]:
        result = await self.chat(messages=messages, tools=None, **kwargs)
        content = result.get("content", "")
        for token in re.findall(r"\S+\s*", content):
            yield token
            await asyncio.sleep(0)
