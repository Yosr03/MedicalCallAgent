
import time
from faster_whisper import WhisperModel


class WhisperEngine:
    def __init__(self, model_size="tiny"):
        print("Chargement du modèle Whisper...")

        start = time.perf_counter()

        self.model = WhisperModel(
            model_size,
            device="cpu",
            compute_type="int8",
        )

        elapsed = time.perf_counter() - start

        print(f"Modèle chargé en {elapsed:.2f} secondes.")

    def transcribe(self, audio_path, language="fr"):
        start = time.perf_counter()

        segments, info = self.model.transcribe(
    audio_path,
    language=language,
    beam_size=5,
    vad_filter=False,
    initial_prompt=(
        "Conversation en français dans un centre "
        "d'imagerie médicale. "
        "Examens : IRM, scanner, radiographie, "
        "échographie, mammographie. "
        "Régions : genou, épaule, cerveau, thorax."
    ),
    condition_on_previous_text=False,
)
        # L'inférence se termine lors de la lecture des segments.
        text = " ".join(
            segment.text.strip() for segment in segments
        ).strip()

        elapsed = time.perf_counter() - start

        return {
            "text": text,
            "language": info.language,
            "transcription_seconds": round(elapsed, 3),
        }
