"""
Voice Service
--------------
Orchestrates TTS and STT. Gracefully disabled if ENABLE_VOICE=false.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Optional

from app.core.config import get_settings
from app.core.exceptions import VoiceNotAvailableError
from app.core.logging import get_logger
from app.voice.stt import STTEngine
from app.voice.tts import TTSEngine

logger = get_logger(__name__)


class VoiceService:
    """Unified voice interface for JARVIS."""

    def __init__(self) -> None:
        settings = get_settings()
        self._enabled = settings.enable_voice
        self._tts: Optional[TTSEngine] = None
        self._stt: Optional[STTEngine] = None

        if self._enabled:
            self._tts = TTSEngine(engine_name=settings.tts_engine)
            self._stt = STTEngine(engine_name=settings.stt_engine)
            logger.info(
                f"[VoiceService] TTS={'ok' if self._tts.available else 'unavailable'} "
                f"STT={'ok' if self._stt.available else 'unavailable'}"
            )
        else:
            logger.info("[VoiceService] Voice disabled (ENABLE_VOICE=false)")

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def tts_available(self) -> bool:
        return bool(self._tts and self._tts.available)

    @property
    def stt_available(self) -> bool:
        return bool(self._stt and self._stt.available)

    def speak(self, text: str) -> None:
        """Speak text aloud if TTS is available."""
        if not self._enabled:
            return
        if not self.tts_available:
            logger.debug("[VoiceService] TTS unavailable — skipping speak()")
            return
        self._tts.speak(text)  # type: ignore[union-attr]

    def listen(self, duration: int = 5) -> Optional[str]:
        """Listen from microphone and return transcribed text."""
        if not self._enabled:
            raise VoiceNotAvailableError("Voice is disabled.")
        if not self.stt_available:
            raise VoiceNotAvailableError("STT engine is not available.")
        return self._stt.transcribe_microphone(duration=duration)  # type: ignore[union-attr]

    def transcribe_file(self, audio_path: str) -> Optional[str]:
        """Transcribe an audio file."""
        if not self.stt_available:
            raise VoiceNotAvailableError("STT engine is not available.")
        return self._stt.transcribe(audio_path)  # type: ignore[union-attr]


# ── Wake-word stub ────────────────────────────────────────────

class WakeWordDetector:
    """
    Stub for wake-word detection (e.g. "Hey JARVIS").
    Ready to be implemented with pvporcupine or openwakeword.
    """

    def __init__(self, keyword: str = "jarvis") -> None:
        self._keyword = keyword
        self._available = False
        logger.info(f"[WakeWord] Stub initialised for keyword='{keyword}'")

    def start(self) -> None:
        logger.info("[WakeWord] start() — not yet implemented")

    def stop(self) -> None:
        logger.info("[WakeWord] stop() — not yet implemented")


@lru_cache(maxsize=1)
def get_voice_service() -> VoiceService:
    return VoiceService()
