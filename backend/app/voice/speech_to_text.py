import asyncio
import os
import tempfile
import threading
from typing import Optional

from app.core.config import settings
from app.core.logger import logger
from app.voice.base import BaseSTT

try:
    from faster_whisper import WhisperModel
except ImportError:
    WhisperModel = None


class WhisperSTT(BaseSTT):
    """Offline speech recognition using a locally cached Faster Whisper model."""

    def __init__(self, model_size: Optional[str] = None):
        self.model_size = model_size or settings.WHISPER_MODEL
        self.device = settings.WHISPER_DEVICE
        self.compute_type = settings.WHISPER_COMPUTE_TYPE
        self._model = None
        self._model_lock = threading.Lock()

    def _get_model(self):
        if WhisperModel is None:
            raise RuntimeError("Local speech recognition is not installed. Run 'pip install faster-whisper'.")
        if self._model is None:
            with self._model_lock:
                if self._model is None:
                    try:
                        self._model = WhisperModel(
                            self.model_size,
                            device=self.device,
                            compute_type=self.compute_type,
                        )
                    except Exception as exc:
                        raise RuntimeError(
                            f"Could not load local Whisper model '{self.model_size}'. "
                            "Connect once to download it, then transcription works offline. "
                            f"Details: {exc}"
                        ) from exc
        return self._model

    def transcribe_bytes_sync(self, audio_bytes: bytes, language: str = "en") -> str:
        extension = ".wav" if audio_bytes.startswith(b"RIFF") else ".webm"
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=extension, delete=False) as audio_file:
                audio_file.write(audio_bytes)
                temp_path = audio_file.name

            whisper_model = self._get_model()
            language_code = language.split("-", 1)[0] if language else None
            segments, _info = whisper_model.transcribe(
                temp_path,
                language=language_code,
                vad_filter=True,
            )
            text = " ".join(segment.text.strip() for segment in segments if segment.text.strip()).strip()
            if not text:
                raise ValueError("Could not understand speech audio. Please speak clearly into the microphone.")
            return text
        except ValueError:
            raise
        except RuntimeError:
            raise
        except Exception as exc:
            logger.error(f"Local Whisper transcription error: {exc}")
            raise RuntimeError(f"Local speech transcription failed: {exc}") from exc
        finally:
            if temp_path and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass

    async def transcribe_audio(self, audio_bytes: bytes, language: Optional[str] = "en-US") -> str:
        """Transcribe uploaded audio without sending it to a remote service."""
        if not audio_bytes or len(audio_bytes) < 100:
            raise ValueError("Audio recording was empty or silent. Please hold the microphone button and speak clearly.")
        return await asyncio.to_thread(self.transcribe_bytes_sync, audio_bytes, language or "en")
