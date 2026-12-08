import time
import uuid
from pathlib import Path

from src.audio.audio_quality import assess_audio_quality
from src.orchestration.ivr_conversation import IVRConversation




def normalize_administrative_stt(text):
    import re
    import unicodedata

    if not isinstance(text, str):
        return text

    normalized = unicodedata.normalize("NFKD", text)

    normalized = "".join(
        c for c in normalized
        if not unicodedata.combining(c)
    ).lower()

    normalized = re.sub(
        r"[^a-z0-9\s]", " ", normalized
    )

    normalized = re.sub(
        r"\s+", " ", normalized
    ).strip()

    pattern = (
        r"(?:(?:bonjour|bonsoir|oui)\s+)*"
        r"(?:quels|quelles) sont vos erreurs d ouverture"
    )

    if re.fullmatch(pattern, normalized):
        return "Quels sont vos horaires d'ouverture ?"

    return text






# STEP112_5_7_STT_GRAMMAR
def normalize_exam_stt_grammar(text):
    import re

    if not isinstance(text, str):
        return text

    if "?" in text:
        return text

    # Correct grammar only. Never replace an uncertain
    # medical modality, anatomical region or laterality.
    pattern = (
        r"^(je souhaiterais|je voudrais|"
        r"je souhaite|je veux)"
        r"\s+(?:de\s+)?(?:faire|passer)"
        r"\s+(?:en|un|une)"
        r"\s+(scanner thoracique|scanner du thorax)"
        r"\s*[.!]?$"
    )

    match = re.fullmatch(
        pattern,
        text.strip(),
        flags=re.IGNORECASE
    )

    if match:
        return "Je voudrais faire un " + match.group(2)

    return text


def select_stt_language(status, language, duration):
    if language not in {"fr", "en"}:
        return None

    expected = {
        "waiting_confirmation",
        "waiting_laterality",
        "waiting_safety_answer",
        "waiting_slot_selection",
        "waiting_patient_name",
        "waiting_patient_age",
        "waiting_final_confirmation",
        "admin_waiting_name",
        "admin_waiting_age",
        "admin_waiting_exam",
        "admin_waiting_date",
        "admin_waiting_new_date",
        "admin_waiting_slot",
        "admin_waiting_confirmation",
        "needs_clarification"
    }

    if status in expected and duration is not None:
        if 0 < duration <= 4.0:
            return language

    return None



# STEP112_5_11_2_SAFE_CLARIFICATION
def targeted_stt_clarification(text, language):
    import re
    import unicodedata

    if not isinstance(text, str):
        return None

    if any(c in text for c in (
        "?", '"', "\u00ab", "\u00bb"
    )):
        return None

    normalized = "".join(
        c for c in unicodedata.normalize(
            "NFKD", text.casefold()
        )
        if not unicodedata.combining(c)
    )

    normalized = re.sub(
        r"[^\w\s]", " ", normalized
    )

    normalized = " ".join(normalized.split())

    if re.search(
        r"\b(?:ne|pas|jamais|not|never|don t|cannot)\b",
        normalized
    ):
        return None

    if language == "fr" and re.fullmatch(
        r"(?:vous|je)\s+[a-z]+\s+"
        r"parler a (?:une secretaire|un secretaire)",
        normalized
    ):
        return (
            "Souhaitez-vous parler \u00e0 une "
            "secr\u00e9taire ? "
            "Si oui, dites agent humain."
        )

    if language == "en" and re.fullmatch(
        r"(?:i would like|i want|i need) to "
        r"(?:book|schedule) (?:a|an) "
        r"(?:brain|cerebral) (?:emery|emory)",
        normalized
    ):
        return (
            "Could you repeat the exact name "
            "of the examination you need?"
        )

    return None


def refine_initial_stt_response(
    result, text, language, initial_branch
):
    # Preserve all existing decisions and safety actions.
    if initial_branch is not None:
        return result

    if result.get("status") != "waiting_ivr_choice":
        return result

    if any(result.get(key) for key in (
        "booking_authorized",
        "booking_completed",
        "automatic_action_allowed",
        "handoff_reason",
        "llm_calls_this_turn"
    )):
        return result

    clarification = targeted_stt_clarification(
        text, language
    )

    if not clarification:
        return result

    return {
        **result,
        "response": clarification,
        "response_language": language,
        "stt_clarification_reason": "ambiguous_stt_request"
    }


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
        self._verification_stt = None
        self._last_dialogue_status = None

    def _get_stt(self):
        if self.stt is None:
            from src.stt.hybrid_engine import HybridSTTEngine
            self.stt = HybridSTTEngine()

        return self.stt

    def _get_tts(self):
        if self.tts is None:
            from src.tts.elevenlabs_engine import HybridTTSEngine
            self.tts = HybridTTSEngine()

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

        elif language not in {"fr", "en", "arabizi"}:
            result["tts_status"] = "unsupported_language"

        else:
            try:
                path = self.output_dir / (
                    uuid.uuid4().hex + ".wav"
                )

                audio = self._get_tts().synthesize(
                    response, path,
                    language=language
                )

                result["audio_path"] = audio["audio_path"]
                result["tts_seconds"] = audio[
                    "synthesis_seconds"
                ]
                result["tts_status"] = "success"
                result["tts_engine"] = audio.get(
                    "engine", "custom"
                )

            except Exception:
                result["tts_status"] = "synthesis_failed"

        result["total_latency_ms"] = round(
            (time.perf_counter() - start) * 1000, 2
        )

        result["response_language"] = language

        if language in {"fr", "en", "arabizi"}:
            self.language = language

        print(
            "[VOICE LATENCY]",
            "status=", result.get("status"),
            "language=", language,
            "tts=", result.get("tts_status"),
            "total_ms=", result["total_latency_ms"]
        )

        return result

    def start(self):

        start = time.perf_counter()
        self.failed_attempts = 0

        self._get_stt()
        self._get_tts()

        agent = getattr(self.conversation, "agent", None)

        if agent is not None:
            from src.frustration.neural_detector import NeuralFrustrationDetector

            if getattr(agent, "_frustration_detector", None) is None:
                agent._frustration_detector = NeuralFrustrationDetector()

            agent._frustration_detector.predict(
                "Bonjour, je souhaite obtenir des informations."
            )

        result = self.conversation.start()
        self._last_dialogue_status = result.get("status")

        return self._render_audio(result, start)

    def _retry(self, reason, start, quality=None):

        print(
            "[VOICE RETRY]",
            reason,
            "quality_reasons=",
            (quality or {}).get("reasons", [])
        )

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

            agent = getattr(self.conversation, "agent", None)
            safety = getattr(agent, "_pre_exam_safety", None)

            if (
                getattr(safety, "status", None)
                == "waiting_safety_answer"
            ):
                messages["fr"] = (
                    "Je n'ai pas bien entendu votre reponse. "
                    "Pouvez-vous repeter, s'il vous plait ?"
                )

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
            language_hint = select_stt_language(
                self._last_dialogue_status,
                self.language,
                quality.get("duration_seconds")
            )

            # STEP122_ANATOMICAL_CONTEXT
            agent = getattr(self.conversation, "agent", None)
            router = getattr(agent, "router", None)
            dialogue = getattr(router, "dialogue", None)
            state = getattr(dialogue, "state", None)

            pending_mri = getattr(
                router, "_pending_generic_mri", None
            )

            if (
                pending_mri
                and pending_mri[0] is state
                and pending_mri[1] in {"fr", "en"}
                and 0 < quality.get("duration_seconds", 0) <= 4
            ):
                language_hint = pending_mri[1]

            # STEP121_FINAL_CONTEXTUAL_STT
            identity_stages = {
                "waiting_patient_name",
                "waiting_patient_age",
                "admin_waiting_name",
                "admin_waiting_age",
                "admin_waiting_date",
                "admin_waiting_exam"
            }

            if (
                self._last_dialogue_status in identity_stages
                and self.language in {"fr", "en"}
            ):
                language_hint = self.language

            transcription = self._get_stt().transcribe(
                audio_path,
                language=language_hint
            )

            print(
                "[STT ROUTING]",
                "hint=", language_hint or "auto",
                "engine=", transcription.get("engine"),
                "fallback=", transcription.get("fallback_used"),
                "ms=", round(
                    float(transcription.get(
                        "transcription_seconds"
                    ) or 0) * 1000, 2
                ),
                flush=True
            )
        except Exception:
            return self._retry(
                "stt_error", start, quality
            )

        text = transcription.get("text", "").strip()
        confidence = transcription.get("confidence", 0)

        from src.safety.pre_exam_safety import interpret_safety_answer
        from src.orchestration.confirmation_interpreter import interpret_confirmation

        print(
            "[ANSWER CHECK]",
            "words=", len(text.split()),
            "safety=", interpret_safety_answer(text),
            "confirmation=", interpret_confirmation(text)["decision"]
        )



        print(
            "[STT]",
            "engine=", transcription.get("engine", "local"),
            "confidence=", confidence,
            "language=", transcription.get("language"),
            "no_speech=", transcription.get("no_speech_probability"),
            "duration=", quality.get("duration_seconds")
        )

        from src.safety.multilingual_emergency import (
            detect_multilingual_emergency
        )

        from src.orchestration.confirmation_interruptions import (
            detect_confirmation_interruption
        )


        # STEP112_5_5_VOICE_SAFETY
        from src.orchestration.ivr_conversation import (
            controlled_handoff_language,
            explicit_human_language
        )

        stt_language = transcription.get("language")

        explicit_language = (
            explicit_human_language(text)
            if text else None
        )

        safety_language = (
            controlled_handoff_language(text)
            if text else None
        )

        emergency = bool(
            text
            and detect_multilingual_emergency(text)[
                "emergency_detected"
            ]
        )

        human_request = bool(
            text and (
                explicit_language
                or detect_confirmation_interruption(text)[
                    "action"
                ] == "human_handoff"
            )
        )

        if emergency or human_request:

            language = (
                safety_language
                or (
                    stt_language
                    if stt_language in {"fr", "en", "arabizi"}
                    else self.language
                )
            )

            self.language = language
            self.conversation.language = language

            result = self.conversation._handoff(
                "emergency" if emergency
                else "explicit_human_request"
            )

            result["response_language"] = language
            result["booking_authorized"] = False
            result["booking_completed"] = False
            result["automatic_action_allowed"] = False

            self._last_dialogue_status = result.get("status")

            return self._render_audio(result, start)

        agent = getattr(self.conversation, "agent", None)
        router = getattr(agent, "router", None)
        dialogue = getattr(router, "dialogue", None)
        state = getattr(dialogue, "state", None)

        contextual_answer = (
            self._last_dialogue_status in {
                "waiting_confirmation",
                "waiting_safety_answer",
                "waiting_final_confirmation",
                "frustration_clarification"
            }
        )

        print(
            "[VOICE CONTEXT]",
            "stage=", self._last_dialogue_status,
            "short_answer_expected=", contextual_answer
        )

        primary = text.casefold().strip().rstrip(".!").strip()

        if (
            contextual_answer
            and self.language == "fr"
            and primary in {"oui", "non"}
            and transcription.get("engine")
                == "groq_whisper_large_v3_turbo"
            and 0 < confidence < transcription.get(
                "confidence_threshold", 0.65
            )
            and transcription.get(
                "no_speech_probability", 1
            ) <= 0.8
        ):
            try:
                from src.stt.whisper_engine import WhisperEngine

                if self._verification_stt is None:
                    self._verification_stt = WhisperEngine()

                verification = self._verification_stt.transcribe(
                    audio_path,
                    language="fr"
                )

                secondary = (
                    verification.get("text", "")
                    .casefold().strip().rstrip(".!").strip()
                )

                verified = (
                    secondary == primary
                    and verification.get("confidence", 0) >= 0.45
                    and verification.get(
                        "no_speech_probability", 1
                    ) <= 0.8
                )

                print(
                    "[DUAL STT]",
                    "agreement=", secondary == primary,
                    "local_confidence=",
                    verification.get("confidence"),
                    "verified=", verified
                )

                if verified:
                    transcription = {
                        **verification,
                        "text": text,
                        "engine": "dual_stt_verified",
                        "confidence_threshold": 0.45,
                        "primary_confidence": confidence
                    }

                    confidence = verification["confidence"]

            except Exception as error:
                print(
                    "[DUAL STT ERROR]",
                    type(error).__name__
                )

        if (
            contextual_answer
            and interpret_safety_answer(text) == "unclear"
            and interpret_confirmation(text)["decision"] == "unclear"
        ):
            print("[CONTEXT CHECK] Unrecognized short answer")

        if (
            not text
            or confidence < transcription.get(
                "confidence_threshold",
                self.confidence_threshold
            )
            or transcription.get(
                "no_speech_probability", 1
            ) > 0.8
        ):
            return self._retry(
                "low_stt_confidence", start, quality
            )

        self.failed_attempts = 0

        # STEP110_SYNTHETIC_TRACE
        import os


        text = normalize_administrative_stt(text)
        text = normalize_exam_stt_grammar(text)

        # Synchronize initial IVR language only after
        # the existing audio confidence checks.
        if (
            self.conversation.branch is None
            and stt_language in {"fr", "en"}
        ):
            self.language = stt_language
            self.conversation.language = stt_language

        dialogue_start = time.perf_counter()

        initial_branch = self.conversation.branch
        result = self.conversation.process(text)

        if self.conversation.branch is None:
            result = refine_initial_stt_response(
                result,
                text,
                stt_language,
                initial_branch
            )

        dialogue_ms = round(
            (time.perf_counter() - dialogue_start) * 1000,
            2
        )

        print(
            "[TURN TIMING]",
            "stt_ms=", round(
                float(transcription.get(
                    "transcription_seconds"
                ) or 0) * 1000, 2
            ),
            "dialogue_ms=", dialogue_ms,
            "status=", result.get("status"),
            "llm_calls=", result.get("llm_calls_this_turn"),
            flush=True
        )

        self._last_dialogue_status = result.get("status")

        print(
            "[DIALOGUE RESULT]",
            "status=", result.get("status"),
            "reason=", result.get("reason"),
            "handoff=", result.get("handoff_reason")
        )



        result["audio_quality"] = quality
        result["stt_confidence"] = confidence
        result["stt_language"] = transcription.get(
            "language"
        )
        result["stt_seconds"] = transcription.get(
            "transcription_seconds"
        )

        return self._render_audio(result, start)
