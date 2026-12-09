import threading
from abc import ABC, abstractmethod
from typing import Callable, Optional, List
from app.core.config import settings
from app.core.logger import logger
from app.voice.speech_to_text import WhisperSTT

try:
    import speech_recognition as sr
    HAS_SR = True
except ImportError:
    HAS_SR = False


class BaseWakeWordEngine(ABC):
    """Abstract Base Class for local Wake-Word detection engines."""

    @property
    @abstractmethod
    def wake_phrases(self) -> List[str]:
        """Returns list of active target wake phrases."""
        pass

    @property
    @abstractmethod
    def is_listening(self) -> bool:
        """Returns whether background wake-word listening is active."""
        pass

    @abstractmethod
    def start_listening(self, callback: Callable[[str], None]) -> bool:
        """Starts background microphone wake-word listener thread."""
        pass

    @abstractmethod
    def stop_listening(self) -> None:
        """Stops background microphone wake-word listener thread."""
        pass


class LocalWakeWordDetector(BaseWakeWordEngine):
    """Local, offline wake-word detector listening for 'Jarvis' or 'Hey Jarvis' keywords.
    
    Operates 100% offline without transmitting microphone streams to cloud services.
    """

    def __init__(self, phrases: Optional[List[str]] = None):
        self._phrases = [p.lower() for p in (phrases or ["jarvis", "hey jarvis", "ok jarvis"])]
        self._is_listening = False
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._callback: Optional[Callable[[str], None]] = None
        self._transcriber = WhisperSTT(model_size=settings.WAKE_WORD_MODEL)

    @property
    def wake_phrases(self) -> List[str]:
        return self._phrases

    @property
    def is_listening(self) -> bool:
        return self._is_listening

    def _listen_loop(self) -> None:
        """Background thread listening loop analyzing microphone audio frames."""
        if not HAS_SR:
            logger.error("WakeWord Engine Error: SpeechRecognition is not installed.")
            self._is_listening = False
            return

        recognizer = sr.Recognizer()
        recognizer.energy_threshold = 300
        recognizer.dynamic_energy_threshold = True

        logger.info(f"Background Wake-Word Engine active. Target phrases: {self._phrases}")

        try:
            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=1.0)
                while not self._stop_event.is_set():
                    try:
                        audio = recognizer.listen(source, timeout=2.0, phrase_time_limit=3.0)
                        try:
                            text = self._transcriber.transcribe_bytes_sync(audio.get_wav_data(), "en").lower().strip()
                            logger.debug(f"WakeWord Frame: '{text}'")

                            for phrase in self._phrases:
                                if phrase in text:
                                    logger.info(f"WAKE WORD DETECTED: '{phrase}' in text '{text}'")
                                    if self._callback:
                                        self._callback(text)
                                    break
                        except ValueError:
                            pass
                        except Exception as exc:
                            logger.error(f"Local wake-word transcription failed: {exc}")
                            self._stop_event.set()
                            break
                    except sr.WaitTimeoutError:
                        continue
        except Exception as e:
            logger.error(f"WakeWord Listener Thread Exception: {str(e)}")
        finally:
            self._is_listening = False
            logger.info("Background Wake-Word Engine stopped.")

    def start_listening(self, callback: Callable[[str], None]) -> bool:
        if self._is_listening:
            logger.info("WakeWord engine is already listening.")
            return True

        if not HAS_SR:
            logger.error("Cannot start WakeWord engine: SpeechRecognition missing.")
            return False

        self._callback = callback
        self._stop_event.clear()
        self._is_listening = True

        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()
        return True

    def stop_listening(self) -> None:
        if not self._is_listening:
            return
        self._stop_event.set()
        self._is_listening = False
        logger.info("Stopping Background Wake-Word Engine...")


default_wake_word_engine = LocalWakeWordDetector()
