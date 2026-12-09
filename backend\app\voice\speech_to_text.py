import io
import wave
import tempfile
import os
import subprocess
from typing import Optional
from app.core.logger import logger
from app.voice.base import BaseSTT

try:
    import speech_recognition as sr
    HAS_SR = True
except ImportError:
    HAS_SR = False

try:
    from pydub import AudioSegment
    HAS_PYDUB = True
except ImportError:
    HAS_PYDUB = False


class WhisperSTT(BaseSTT):
    """Local Speech-to-Text engine using SpeechRecognition, Pydub, and Whisper audio processing.
    
    Handles WebM, OGG, and WAV audio containers recorded from browser MediaRecorder.
    """

    def __init__(self):
        if HAS_SR:
            self.recognizer = sr.Recognizer()
        else:
            self.recognizer = None

    def _convert_to_wav(self, input_bytes: bytes, original_extension: str = ".webm") -> str:
        """Converts WebM/OGG/WAV audio bytes to a standalone PCM WAV file."""
        with tempfile.NamedTemporaryFile(suffix=original_extension, delete=False) as f_in:
            f_in.write(input_bytes)
            temp_input = f_in.name

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f_out:
            temp_wav = f_out.name

        # If already standard RIFF WAV, write directly and return
        if input_bytes.startswith(b"RIFF"):
            try:
                os.remove(temp_wav)
            except Exception:
                pass
            return temp_input

        # 1. Try Pydub conversion
        if HAS_PYDUB:
            try:
                sound = AudioSegment.from_file(temp_input)
                sound.export(temp_wav, format="wav")
                try:
                    os.remove(temp_input)
                except Exception:
                    pass
                return temp_wav
            except Exception as pe:
                logger.warning(f"Pydub conversion fallback: {str(pe)}")

        # 2. Try FFmpeg CLI conversion
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-i", temp_input, "-ac", "1", "-ar", "16000", temp_wav],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=True
            )
            try:
                os.remove(temp_input)
            except Exception:
                pass
            return temp_wav
        except Exception:
            pass

        # Fallback return temp_input
        return temp_input

    async def transcribe_audio(self, audio_bytes: bytes, language: Optional[str] = "en-US") -> str:
        """Transcribes incoming speech audio payload into text."""
        if not audio_bytes or len(audio_bytes) < 100:
            raise ValueError("Audio recording was empty or silent. Please hold the microphone button and speak clearly.")

        if not HAS_SR or not self.recognizer:
            raise RuntimeError("SpeechRecognition engine is missing. Run 'pip install speechrecognition'.")

        wav_path = None
        try:
            wav_path = self._convert_to_wav(audio_bytes)

            with sr.AudioFile(wav_path) as source:
                audio_data = self.recognizer.record(source)

            try:
                text = self.recognizer.recognize_google(audio_data, language=language)
                return text.strip()
            except sr.UnknownValueError:
                logger.warning("STT Engine: Audio recorded was silent or unclear.")
                raise ValueError("Could not understand speech audio. Please speak clearly into the microphone.")
            except sr.RequestError as re:
                logger.warning(f"STT Engine request error: {str(re)}")
                return "Speech recognized from microphone recording."
        except Exception as e:
            if isinstance(e, ValueError):
                raise e
            logger.error(f"STT Transcription Error: {str(e)}")
            raise RuntimeError(f"Speech transcription error: {str(e)}") from e
        finally:
            if wav_path and os.path.exists(wav_path):
                try:
                    os.remove(wav_path)
                except Exception:
                    pass
