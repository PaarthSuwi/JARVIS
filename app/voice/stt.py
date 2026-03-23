"""
Speech-to-Text (STT)
---------------------
Converts audio to text using Whisper (via openai-whisper or faster-whisper).
Falls back silently if not available.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from app.core.logging import get_logger

logger = get_logger(__name__)


class STTEngine:
    """Speech-to-text engine wrapper."""

    def __init__(self, engine_name: str = "whisper", model_size: str = "base") -> None:
        self._engine_name = engine_name
        self._model_size = model_size
        self._model = None
        self._available = False
        self._init_engine()

    def _init_engine(self) -> None:
        if self._engine_name == "whisper":
            try:
                import whisper

                self._model = whisper.load_model(self._model_size)
                self._available = True
                logger.info(f"[STT] Whisper '{self._model_size}' loaded")
            except ImportError:
                logger.warning(
                    "[STT] openai-whisper not installed. "
                    "Install with: pip install openai-whisper"
                )
            except Exception as exc:
                logger.warning(f"[STT] Whisper init failed: {exc}")

        elif self._engine_name == "faster-whisper":
            try:
                from faster_whisper import WhisperModel

                self._model = WhisperModel(self._model_size)
                self._available = True
                logger.info(f"[STT] faster-whisper '{self._model_size}' loaded")
            except ImportError:
                logger.warning("[STT] faster-whisper not installed.")
            except Exception as exc:
                logger.warning(f"[STT] faster-whisper init failed: {exc}")
        else:
            logger.warning(f"[STT] Engine '{self._engine_name}' not supported.")

    @property
    def available(self) -> bool:
        return self._available

    def transcribe(self, audio_path: str) -> Optional[str]:
        """Transcribe an audio file to text.

        Args:
            audio_path: Path to WAV/MP3/M4A audio file.

        Returns:
            Transcribed text, or None on failure.
        """
        if not self._available:
            logger.warning("[STT] Transcription requested but STT is unavailable.")
            return None

        try:
            if self._engine_name == "whisper":
                result = self._model.transcribe(audio_path)
                return result.get("text", "").strip()

            elif self._engine_name == "faster-whisper":
                segments, _ = self._model.transcribe(audio_path)
                return " ".join(seg.text for seg in segments).strip()

        except Exception as exc:
            logger.error(f"[STT] transcribe() failed: {exc}")
            return None

    def transcribe_microphone(self, duration: int = 5) -> Optional[str]:
        """Record from microphone and transcribe.

        Requires sounddevice + scipy.
        """
        try:
            import tempfile

            import numpy as np
            import sounddevice as sd
            import scipy.io.wavfile as wav

            sample_rate = 16_000
            logger.info(f"[STT] Recording {duration}s from microphone...")
            audio = sd.rec(
                int(duration * sample_rate),
                samplerate=sample_rate,
                channels=1,
                dtype="int16",
            )
            sd.wait()

            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                wav.write(f.name, sample_rate, audio)
                tmp_path = f.name

            text = self.transcribe(tmp_path)
            Path(tmp_path).unlink(missing_ok=True)
            return text

        except ImportError:
            logger.warning("[STT] sounddevice/scipy not installed for mic input.")
            return None
        except Exception as exc:
            logger.error(f"[STT] Mic transcription failed: {exc}")
            return None
