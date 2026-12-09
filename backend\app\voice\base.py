from abc import ABC, abstractmethod
from typing import Optional, AsyncGenerator


class BaseSTT(ABC):
    """Abstract Base Class for Speech-to-Text engine (Whisper)."""

    @abstractmethod
    async def transcribe_audio(self, audio_bytes: bytes, language: Optional[str] = None) -> str:
        """Transcribes incoming raw audio payload into text."""
        pass


class BaseTTS(ABC):
    """Abstract Base Class for Text-to-Speech engine (Piper)."""

    @abstractmethod
    async def synthesize_speech(self, text: str, voice_id: Optional[str] = None) -> bytes:
        """Synthesizes text input into audio bytes."""
        pass

    @abstractmethod
    async def stream_synthesized_speech(self, text: str) -> AsyncGenerator[bytes, None]:
        """Streams audio chunks for real-time spoken playback."""
        pass
