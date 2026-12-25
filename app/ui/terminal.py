"""
JARVIS Terminal Interface
--------------------------
A rich interactive terminal UI for JARVIS.
Supports:
  - Conversational chat
  - Conversation history
  - Commands: /new, /history, /tools, /clear, /voice, /quit
  - Voice input (if enabled)
  - Streaming responses (if enabled)

Usage:
    python -m app.ui.terminal
    # or via main.py:
    python main.py --mode terminal
"""

from __future__ import annotations

import asyncio
import os
import sys
from typing import Optional

# Try to import rich for pretty output
try:
    from rich.console import Console
    from rich.markdown import Markdown
    from rich.markup import escape as rich_escape
    from rich.panel import Panel
    from rich.prompt import Prompt
    from rich.rule import Rule
    from rich.text import Text
    from rich import print as rprint

    HAS_RICH = True
except ImportError:
    HAS_RICH = False

    def rich_escape(value: str) -> str:
        return value

from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.memory.database import init_db_sync
from app.memory.service import get_memory_service
from app.models.chat import ChatRequest
from app.services.chat_service import ChatService, get_chat_service

logger = get_logger(__name__)

BANNER = r"""
     ██╗ █████╗ ██████╗ ██╗   ██╗██╗███████╗
     ██║██╔══██╗██╔══██╗██║   ██║██║██╔════╝
     ██║███████║██████╔╝██║   ██║██║███████╗
██   ██║██╔══██║██╔══██╗╚██╗ ██╔╝██║╚════██║
╚█████╔╝██║  ██║██║  ██║ ╚████╔╝ ██║███████║
 ╚════╝ ╚═╝  ╚═╝╚═╝  ╚═╝  ╚═══╝  ╚═╝╚══════╝
"""

HELP_TEXT = """
Commands:
  /new          — Start a new conversation
  /history      — Show conversation history
  /tools        — List available tools
  /clear        — Clear screen
  /voice        — Toggle voice input (if enabled)
  /quit, /exit  — Exit JARVIS
  /help         — Show this help

Just type to chat.
"""


class TerminalUI:
    """Interactive JARVIS terminal interface."""

    def __init__(self) -> None:
        self._settings = get_settings()
        self._service: Optional[ChatService] = None
        self._conv_id: Optional[str] = None
        self._voice_enabled = False

        if HAS_RICH:
            self._console = Console()
        else:
            self._console = None

    # ── I/O helpers ───────────────────────────────────────────

    def _print(self, text: str, style: str = "") -> None:
        if HAS_RICH and self._console:
            if style:
                self._console.print(text, style=style)
            else:
                self._console.print(text)
        else:
            print(text)

    def _print_banner(self) -> None:
        if HAS_RICH and self._console:
            self._console.print(BANNER, style="bold cyan")
            self._console.print(
                f"  v{self._settings.app_version} | Model: {self._settings.model_name} | "
                f"Type /help for commands\n",
                style="dim",
            )
        else:
            print(BANNER)
            print(f"  v{self._settings.app_version} | {self._settings.model_name}")

    def _print_jarvis(self, text: str) -> None:
        if HAS_RICH and self._console:
            self._console.print(Panel(Markdown(text), title="[bold cyan]JARVIS[/]", border_style="cyan"))
        else:
            print(f"\n[JARVIS] {text}\n")

    def _print_error(self, text: str) -> None:
        if HAS_RICH and self._console:
            self._console.print(f"[red]Error: {rich_escape(text)}[/red]")
        else:
            print(f"Error: {text}", file=sys.stderr)

    def _get_input(self, prompt: str = "You") -> str:
        if HAS_RICH and self._console:
            return Prompt.ask(f"[bold green]{prompt}[/bold green]")
        else:
            return input(f"{prompt}> ").strip()

    # ── Commands ──────────────────────────────────────────────

    async def _cmd_new(self) -> None:
        memory = get_memory_service()
        self._conv_id = await memory.start_conversation()
        self._print(f"\n  New conversation started: {self._conv_id}", style="dim")

    async def _cmd_history(self) -> None:
        memory = get_memory_service()
        convs = await memory.list_conversations(limit=10)
        if not convs:
            self._print("  No conversations yet.", style="dim")
            return
        self._print("\n  Recent conversations:", style="bold")
        for c in convs:
            title = c.get("title") or "Untitled"
            self._print(f"  • {c['id'][:8]}… | {title} | {c['updated_at']}", style="dim")

    def _cmd_tools(self) -> None:
        from app.tools.registry import get_tool_registry
        registry = get_tool_registry()
        self._print("\n  Available tools:", style="bold")
        for t in registry.list_tools():
            if HAS_RICH:
                self._print(
                    f"  • [cyan]{rich_escape(t.name)}[/cyan] — {rich_escape(t.description)}"
                )
            else:
                self._print(f"  • {t.name} — {t.description}")

    def _cmd_help(self) -> None:
        self._print(HELP_TEXT)

    def _cmd_clear(self) -> None:
        os.system("clear" if os.name != "nt" else "cls")

    # ── Main loop ─────────────────────────────────────────────

    async def run(self) -> None:
        """Main interactive loop."""
        # Setup
        settings = get_settings()
        setup_logging(settings.log_level, settings.log_file)
        init_db_sync()

        self._service = get_chat_service()
        self._conv_id = await get_memory_service().start_conversation()

        self._print_banner()
        self._print(
            f"  Conversation: {self._conv_id[:8]}… | Type /new to start fresh\n",
            style="dim",
        )

        while True:
            try:
                # Get input
                user_input = self._get_input("You").strip()
                if not user_input:
                    continue

                # Handle commands
                cmd = user_input.lower()
                if cmd in ("/quit", "/exit", "/q"):
                    self._print("\n  Goodbye. JARVIS signing off.", style="bold cyan")
                    break
                elif cmd == "/new":
                    await self._cmd_new()
                    continue
                elif cmd == "/history":
                    await self._cmd_history()
                    continue
                elif cmd == "/tools":
                    self._cmd_tools()
                    continue
                elif cmd == "/clear":
                    self._cmd_clear()
                    continue
                elif cmd in ("/help", "/?"):
                    self._cmd_help()
                    continue
                elif cmd == "/voice":
                    self._voice_enabled = not self._voice_enabled
                    self._print(
                        f"  Voice input {'enabled' if self._voice_enabled else 'disabled'}",
                        style="dim",
                    )
                    continue

                # Process chat
                request = ChatRequest(
                    message=user_input,
                    conversation_id=self._conv_id,
                    enable_tools=True,
                    stream=False,
                )
                response = await self._service.handle_message(request)
                self._conv_id = response.conversation_id

                # Display response
                self._print_jarvis(response.response)

                # Show tools used
                if response.tools_used:
                    self._print(
                        f"  Tools used: {', '.join(response.tools_used)}",
                        style="dim",
                    )

                # Speak if voice enabled
                if self._voice_enabled:
                    from app.voice.service import get_voice_service
                    voice = get_voice_service()
                    if voice.tts_available:
                        voice.speak(response.response)

            except KeyboardInterrupt:
                self._print("\n\n  (Ctrl+C caught — type /quit to exit)", style="dim")
                continue
            except EOFError:
                break
            except Exception as exc:
                self._print_error(str(exc))
                logger.exception(f"Terminal error: {exc}")


def run_terminal() -> None:
    """Entry point for the terminal UI."""
    ui = TerminalUI()
    asyncio.run(ui.run())


if __name__ == "__main__":
    run_terminal()
