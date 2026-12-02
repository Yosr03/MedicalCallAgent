import time
import math

from faster_whisper import WhisperModel


class WhisperEngine:

    def __init__(self, model_size="tiny"):

        start = time.perf_counter()

        self.model = WhisperModel(
            model_size,
            device="cpu",
            compute_type="int8"
        )

        print(
            f"Whisper loaded in "
            f"{time.perf_counter() - start:.2f}s"
        )

    def transcribe(self, audio_path, language=None):

        start = time.perf_counter()

        prompt = None

        if language == "fr":
            prompt = (
                "Centre d'imagerie medicale. "
                "IRM, scanner, radiographie, "
                "echographie, mammographie."
            )

        segments, info = self.model.transcribe(
            str(audio_path),
            language=language,
            beam_size=5,
            vad_filter=False,
            initial_prompt=prompt,
            condition_on_previous_text=False
        )

        segments = list(segments)

        text = " ".join(
            segment.text.strip()
            for segment in segments
        ).strip()

        scores = [
            math.exp(min(0.0, segment.avg_logprob))
            for segment in segments
            if math.isfinite(segment.avg_logprob)
        ]

        confidence = (
            sum(scores) / len(scores)
            if scores else 0.0
        )

        no_speech = max(
            (segment.no_speech_prob for segment in segments),
            default=1.0
        )

        return {
            "text": text,
            "language": info.language,
            "language_probability": info.language_probability,
            "confidence": round(confidence, 4),
            "confidence_type": "mean_exp_avg_logprob",
            "no_speech_probability": round(no_speech, 4),
            "transcription_seconds": round(
                time.perf_counter() - start, 3
            )
        }
