import time
import uuid
from pathlib import Path

from src.audio.audio_quality import assess_audio_quality
from src.orchestration.ivr_conversation import IVRConversation


class VoiceConversation:

    def __init__(
        self,
        conversation=None,
        stt=None,
        tts=None,
        language="fr",
        confidence_threshold=0.45,
        output_dir="data/audio/responses"
    ):

        self.conversation = (
            conversation
            if conversation is not None
            else IVRConversation(language=language)
        )

        self.stt = stt
        self.tts = tts
        self.language = language
        self.confidence_threshold = confidence_threshold
        self.output_dir = Path(output_dir)
        self.failed_attempts = 0

    def _get_stt(self):
        if self.stt is None:
            from src.stt.whisper_engine import WhisperEngine
            self.stt = WhisperEngine()

        return self.stt

    def _get_tts(self):
        if self.tts is None:
            from src.tts.piper_engine import PiperEngine
            self.tts = PiperEngine()

        return self.tts

    def _render_audio(self, result, start):

        result = dict(result)
        result["audio_path"] = None

        response = result.get("response")
        language = result.get(
            "response_language", self.language
        )

        if not response:
            result["tts_status"] = "missing_response"

        elif language != "fr":
            result["tts_status"] = "unsupported_language"

        else:
            try:
                path = self.output_dir / (
                    uuid.uuid4().hex + ".wav"
                )

                audio = self._get_tts().synthesize(
                    response, path
                )

                result["audio_path"] = audio["audio_path"]
                result["tts_seconds"] = audio[
                    "synthesis_seconds"
                ]
                result["tts_status"] = "success"

            except Exception:
                result["tts_status"] = "synthesis_failed"

        result["total_latency_ms"] = round(
            (time.perf_counter() - start) * 1000, 2
        )

        return result

    def start(self):

        start = time.perf_counter()
        self.failed_attempts = 0

        result = self.conversation.start()

        return self._render_audio(result, start)

    def _retry(self, reason, start, quality=None):

        self.failed_attempts += 1

        if self.failed_attempts >= 2:

            result = self.conversation._handoff(
                "unusable_audio"
            )

        else:

            messages = {
                "fr": (
                    "Je n'ai pas bien compris. "
                    "Pouvez-vous repeter votre demande ?"
                ),
                "en": (
                    "I could not understand you. "
                    "Could you repeat your request?"
                ),
                "arabizi": (
                    "Ma fhemtch behi. "
                    "Tnajjem t3awed talbek?"
                )
            }

            result = {
                "status": "audio_retry_required",
                "response": messages.get(
                    self.language, messages["fr"]
                ),
                "booking_authorized": False,
                "booking_completed": False,
                "llm_calls_this_turn": 0
            }

        result["audio_failure_reason"] = reason
        result["audio_quality"] = quality

        return self._render_audio(result, start)

    def process_audio(self, audio_path):

        start = time.perf_counter()

        if self.conversation.branch == "human_transfer":
            result = self.conversation._handoff(
                "previous_handoff"
            )
            return self._render_audio(result, start)

        quality = assess_audio_quality(audio_path)

        if not quality["accepted"]:
            return self._retry(
                "degraded_audio", start, quality
            )

        try:
            transcription = self._get_stt().transcribe(
                audio_path,
                language=None
            )
        except Exception:
            return self._retry(
                "stt_error", start, quality
            )

        text = transcription.get("text", "").strip()
        confidence = transcription.get("confidence", 0)

        from src.safety.multilingual_emergency import (
            detect_multilingual_emergency
        )

        from src.orchestration.confirmation_interruptions import (
            detect_confirmation_interruption
        )

        if text and (
            detect_multilingual_emergency(text)["emergency_detected"]
            or detect_confirmation_interruption(text)["action"]
            == "human_handoff"
        ):
            result = self.conversation._handoff(
                "safety_request"
            )

            return self._render_audio(result, start)

        if (
            not text
            or confidence < self.confidence_threshold
            or transcription.get(
                "no_speech_probability", 1
            ) > 0.8
        ):
            return self._retry(
                "low_stt_confidence", start, quality
            )

        self.failed_attempts = 0

        result = self.conversation.process(text)

        result["audio_quality"] = quality
        result["stt_confidence"] = confidence
        result["stt_language"] = transcription.get(
            "language"
        )
        result["stt_seconds"] = transcription.get(
            "transcription_seconds"
        )

        return self._render_audio(result, start)
