
import time
import wave
from pathlib import Path

from piper import PiperVoice

import sounddevice as sd
import soundfile as sf

class PiperEngine:
    def __init__(self):
        model_path = Path(
            "models/tts/fr_FR-siwis-medium.onnx"
        )

        print("Chargement du modèle Piper TTS...")
        start = time.perf_counter()

        self.voice = PiperVoice.load(str(model_path))

        elapsed = time.perf_counter() - start
        print(f"Modèle TTS chargé en {elapsed:.2f} secondes.")

    def synthesize(self, text, output_path):
        output_path = Path(output_path)
        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        start = time.perf_counter()

        with wave.open(str(output_path), "wb") as wav_file:
            self.voice.synthesize_wav(text, wav_file)

        elapsed = time.perf_counter() - start

        return {
            "audio_path": str(output_path),
            "synthesis_seconds": round(elapsed, 3),
        }


    def speak(self, text, output_path):
        result = self.synthesize(text, output_path)

        audio, sample_rate = sf.read(
            result["audio_path"],
            dtype="float32"
        )

        print("Agent :", text)

        sd.play(audio, sample_rate)
        sd.wait()

        return result
