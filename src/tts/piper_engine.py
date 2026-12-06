import time
import wave
from pathlib import Path
from threading import RLock

from piper import PiperVoice

import sounddevice as sd
import soundfile as sf


class PiperEngine:

    MODELS = {
        "fr": "fr_FR-siwis-medium.onnx",
        "en": "en_US-lessac-medium.onnx"
    }

    def __init__(self):
        self.voices = {}
        self.lock = RLock()
        self.voice = self.get_voice("fr")

    def get_voice(self, language):

        if language not in self.MODELS:
            raise ValueError("Unsupported TTS language")

        with self.lock:

            if language not in self.voices:

                path = Path("models/tts") / self.MODELS[language]

                start = time.perf_counter()

                self.voices[language] = PiperVoice.load(
                    str(path)
                )

                print(
                    "[TTS MODEL]",
                    language,
                    round(time.perf_counter() - start, 3),
                    "seconds"
                )

            return self.voices[language]

    def synthesize(self, text, output_path, language="fr"):

        output_path = Path(output_path)
        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        start = time.perf_counter()

        with self.lock:

            voice = self.get_voice(language)

            with wave.open(str(output_path), "wb") as wav_file:
                voice.synthesize_wav(text, wav_file)

        return {
            "audio_path": str(output_path),
            "language": language,
            "synthesis_seconds": round(
                time.perf_counter() - start, 3
            )
        }

    def speak(self, text, output_path, language="fr"):

        result = self.synthesize(
            text, output_path, language
        )

        audio, sample_rate = sf.read(
            result["audio_path"],
            dtype="float32"
        )

        sd.play(audio, sample_rate)
        sd.wait()

        return result
