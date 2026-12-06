import os
import math
import time
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq


class GroqEngine:

    def __init__(self):
        load_dotenv(dotenv_path=".env")

        if not os.getenv("GROQ_API_KEY"):
            raise RuntimeError("GROQ_API_KEY missing")

        self.client = Groq(
            timeout=3.0,
            max_retries=0
        )

        self.model = "whisper-large-v3-turbo"

    def transcribe(self, audio_path, language=None):

        start = time.perf_counter()

        options = {
            "model": self.model,
            "temperature": 0,
            "response_format": "verbose_json"
        }

        if language in ("fr", "en"):
            options["language"] = language

        # STEP112_5_10_MEDICAL_PROMPT
        if language is None:
            options['prompt'] = 'Transcription verbatim of a conversation in French or English at a medical imaging centre. Preserve the original spoken language, negations, numbers and laterality. Transcription en francais ou en anglais, sans traduction ni ajout. Medical vocabulary: MRI, CT scan, X-ray, ultrasound, appointment, receptionist. IRM, scanner, radiographie, echographie, rendez-vous, secretaire.'

        if language == "fr":
            options["prompt"] = (
                "Conversation telephonique en francais, "
                "avec des reponses courtes et des phrases naturelles."
            )

        elif language == "en":
            options["prompt"] = (
                "Telephone conversation in English, "
                "with short answers and natural sentences."
            )

        with Path(audio_path).open("rb") as audio:
            result = self.client.audio.transcriptions.create(
                file=audio,
                **options
            )

        data = result.model_dump()
        segments = data.get("segments") or []

        scores = [
            math.exp(min(0.0, s["avg_logprob"]))
            for s in segments
            if s.get("avg_logprob") is not None
            and math.isfinite(s["avg_logprob"])
        ]

        silence = [
            s["no_speech_prob"]
            for s in segments
            if s.get("no_speech_prob") is not None
        ]

        confidence = (
            sum(scores) / len(scores)
            if scores else 0.0
        )

        detected_language = str(
            data.get("language") or ""
        ).lower()

        detected_language = {
            "french": "fr",
            "english": "en",
            "arabic": "ar"
        }.get(detected_language, detected_language)

        return {
            "text": (result.text or "").strip(),
            "language": detected_language,
            "language_probability": None,
            "confidence": round(confidence, 4),
            "confidence_type": "mean_exp_avg_logprob",
            "no_speech_probability": max(silence, default=1.0),
            "transcription_seconds": round(
                time.perf_counter() - start, 3
            ),
            "engine": "groq_whisper_large_v3_turbo",
            "confidence_threshold": 0.65
        }
