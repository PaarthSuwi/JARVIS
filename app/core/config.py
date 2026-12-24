"""
JARVIS Configuration Module
----------------------------
Loads and validates all environment variables using Pydantic Settings.
Single source of truth for all app configuration.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All JARVIS configuration loaded from environment / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ──────────────────────────────────────────
    app_name: str = Field(default="JARVIS")
    app_version: str = Field(default="1.0.0")
    debug: bool = Field(default=False)
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)

    # ── LLM ──────────────────────────────────────────────────
    model_provider: str = Field(default="offline")
    api_key: str = Field(default="")
    base_url: str = Field(default="https://api.openai.com/v1")
    model_name: str = Field(default="jarvis-offline")
    max_tokens: int = Field(default=2048)
    temperature: float = Field(default=0.7)
    enable_streaming: bool = Field(default=True)

    # ── Memory ───────────────────────────────────────────────
    db_path: str = Field(default="data/jarvis.db")
    context_window_size: int = Field(default=20)
    enable_vector_memory: bool = Field(default=False)
    vector_db_path: str = Field(default="data/vector_db")

    # ── Voice ─────────────────────────────────────────────────
    enable_voice: bool = Field(default=False)
    tts_engine: str = Field(default="pyttsx3")
    stt_engine: str = Field(default="whisper")

    # ── Security ─────────────────────────────────────────────
    workspace_root: str = Field(default="data/workspace")
    enable_shell_tool: bool = Field(default=False)
    allowed_shell_commands: str = Field(default="ls,cat,pwd,echo,date")
    enable_python_tool: bool = Field(default=True)

    # ── Logging ──────────────────────────────────────────────
    log_level: str = Field(default="INFO")
    log_file: str = Field(default="logs/jarvis.log")

    # ── Personality ──────────────────────────────────────────
    jarvis_persona: str = Field(
        default=(
            "You are JARVIS, an intelligent AI assistant. You are concise, precise, "
            "and action-oriented. You prefer doing over explaining. You speak like a "
            "highly capable co-pilot, not a chatbot. When you can act, you act. "
            "When you must explain, you are brief and clear."
        )
    )

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v = v.upper()
        if v not in allowed:
            raise ValueError(f"log_level must be one of {allowed}")
        return v

    @field_validator("temperature")
    @classmethod
    def validate_temperature(cls, v: float) -> float:
        if not 0.0 <= v <= 2.0:
            raise ValueError("temperature must be between 0.0 and 2.0")
        return v

    @property
    def allowed_shell_commands_list(self) -> List[str]:
        return [cmd.strip() for cmd in self.allowed_shell_commands.split(",") if cmd.strip()]

    @property
    def db_path_resolved(self) -> Path:
        return Path(self.db_path).resolve()

    @property
    def workspace_root_resolved(self) -> Path:
        p = Path(self.workspace_root).resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    def ensure_directories(self) -> None:
        """Create all required directories on startup."""
        dirs = [
            Path(self.db_path).parent,
            Path(self.log_file).parent,
            Path(self.workspace_root),
            Path("data"),
            Path("logs"),
        ]
        if self.enable_vector_memory:
            dirs.append(Path(self.vector_db_path))
        for d in dirs:
            d.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance. Call once, reuse everywhere."""
    settings = Settings()
    settings.ensure_directories()
    return settings
