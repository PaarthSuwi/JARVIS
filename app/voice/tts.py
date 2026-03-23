"""
Text-to-Speech (TTS)
---------------------
Converts text to audio. Uses pyttsx3 (offline, cross-platform).
Falls back silently if not available.
"""

from __future__ import annotations

from typing import Optional

from app.core.logging import get_logger

logger = get_logger(__name__)


class TTSEngine:
    """Text-to-speech engine wrapper."""

    def __init__(self, engine_name: str = "pyttsx3") -> None:
        self._engine_name = engine_name
        self._engine = None
        self._available = False
        self._init_engine()

    def _init_engine(self) -> None:
        if self._engine_name == "pyttsx3":
            try:
                import pyttsx3

                self._engine = pyttsx3.init()
                # Configure voice properties
                self._engine.setProperty("rate", 180)  # words per minute
                self._engine.setProperty("volume", 1.0)
                self._available = True
                logger.info("[TTS] pyttsx3 initialised")
            except Exception as exc:
                logger.warning(f"[TTS] pyttsx3 unavailable: {exc}")
        else:
            logger.warning(f"[TTS] Engine '{self._engine_name}' not supported yet.")

    @property
    def available(self) -> bool:
        return self._available

    def speak(self, text: str) -> None:
        """Speak text aloud (blocking)."""
        if not self._available or not self._engine:
            logger.debug("[TTS] speak() called but TTS unavailable — skipping")
            return
        try:
            self._engine.say(text)
            self._engine.runAndWait()
        except Exception as exc:
            logger.error(f"[TTS] speak() failed: {exc}")

    def set_rate(self, rate: int) -> None:
        if self._engine:
            self._engine.setProperty("rate", rate)

    def set_volume(self, volume: float) -> None:
        if self._engine:
            self._engine.setProperty("volume", volume)
