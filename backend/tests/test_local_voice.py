import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.voice.speech_to_text import WhisperSTT
from app.voice import wake_word


class _FakeModel:
    def __init__(self, *_args, **_kwargs):
        self.language = None

    def transcribe(self, audio_path, **kwargs):
        self.language = kwargs.get("language")
        with open(audio_path, "rb") as audio_file:
            self.audio = audio_file.read()
        return iter([SimpleNamespace(text="  hello "), SimpleNamespace(text=" JARVIS ")]), SimpleNamespace()


class LocalVoiceTests(unittest.TestCase):
    def test_stt_uses_local_model_and_normalizes_language(self):
        with patch("app.voice.speech_to_text.WhisperModel", _FakeModel):
            engine = WhisperSTT(model_size="tiny")
            result = asyncio.run(engine.transcribe_audio(b"RIFF" + b"0" * 200, language="en-US"))
        self.assertEqual(result, "hello JARVIS")
        self.assertEqual(engine._model.language, "en")

    def test_stt_reports_missing_local_dependency_without_network_fallback(self):
        with patch("app.voice.speech_to_text.WhisperModel", None):
            engine = WhisperSTT(model_size="tiny")
            with self.assertRaisesRegex(RuntimeError, "pip install faster-whisper"):
                engine.transcribe_bytes_sync(b"RIFF" + b"0" * 200, "en")

    def test_wake_word_uses_local_transcription(self):
        detector = wake_word.LocalWakeWordDetector(phrases=["hey jarvis"])
        detected = []

        class FakeTranscriber:
            def transcribe_bytes_sync(self, audio, language):
                self.audio = audio
                self.language = language
                return "Hey Jarvis"

        class FakeAudio:
            def get_wav_data(self):
                return b"RIFF" + b"0" * 200

        class FakeRecognizer:
            energy_threshold = 0
            dynamic_energy_threshold = False

            def adjust_for_ambient_noise(self, _source, duration):
                self.duration = duration

            def listen(self, _source, timeout, phrase_time_limit):
                self.timeout = timeout
                self.phrase_time_limit = phrase_time_limit
                return FakeAudio()

        class FakeMicrophone:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

        class FakeSpeechRecognition:
            Recognizer = FakeRecognizer
            Microphone = FakeMicrophone

        transcriber = FakeTranscriber()
        detector._transcriber = transcriber
        detector._callback = lambda phrase: (detected.append(phrase), detector._stop_event.set())
        with patch.object(wake_word, "HAS_SR", True), patch.object(wake_word, "sr", FakeSpeechRecognition):
            detector._listen_loop()

        self.assertEqual(detected, ["hey jarvis"])
        self.assertTrue(transcriber.audio.startswith(b"RIFF"))
        self.assertEqual(transcriber.language, "en")


if __name__ == "__main__":
    unittest.main()
