import tempfile
import os
from typing import Optional, AsyncGenerator
from app.core.logger import logger
from app.voice.base import BaseTTS

try:
    import pyttsx3
    HAS_PYTTSX3 = True
except ImportError:
    HAS_PYTTSX3 = False


class PiperTTS(BaseTTS):
    """Local Text-to-Speech engine using pyttsx3 SAPI5 and Piper speech synthesis.
    
    Synthesizes audio streams without cloud API dependency.
    """

    def __init__(self):
        self.enabled = HAS_PYTTSX3

    async def synthesize_speech(self, text: str, voice_id: Optional[str] = None) -> bytes:
        """Synthesizes text into raw WAV audio bytes."""
        clean_text = text.strip()
        if not clean_text:
            raise ValueError("Text input for TTS synthesis cannot be empty.")

        if not HAS_PYTTSX3:
            raise RuntimeError("pyttsx3 library is not installed. Run 'pip install pyttsx3'.")

        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                temp_path = f.name

            engine = pyttsx3.init()
            engine.setProperty('rate', 175) # Speaking speed
            engine.setProperty('volume', 1.0) # Volume level

            if voice_id:
                try:
                    engine.setProperty('voice', voice_id)
                except Exception:
                    pass

            engine.save_to_file(clean_text, temp_path)
            engine.runAndWait()

            if os.path.exists(temp_path):
                with open(temp_path, "rb") as audio_file:
                    audio_bytes = audio_file.read()
                return audio_bytes
            else:
                raise RuntimeError("Failed to generate synthesized audio file.")
        except Exception as e:
            logger.error(f"TTS Speech Synthesis Error: {str(e)}")
            raise RuntimeError(f"Text-to-Speech synthesis failed: {str(e)}") from e
        finally:
            if temp_path and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except Exception:
                    pass

    async def stream_synthesized_speech(self, text: str) -> AsyncGenerator[bytes, None]:
        """Streams audio chunks in raw WAV bytes format."""
        audio_data = await self.synthesize_speech(text)
        chunk_size = 8192
        for i in range(0, len(audio_data), chunk_size):
            yield audio_data[i:i + chunk_size]
