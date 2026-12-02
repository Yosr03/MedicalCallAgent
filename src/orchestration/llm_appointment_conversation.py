
from src.orchestration.appointment_conversation import (
    AppointmentConversation
)
from src.llm.gemini_agent import GeminiAgent
from src.llm.exam_revalidator import revalidate_exam


class LLMAppointmentConversation(AppointmentConversation):

    def __init__(self, reference=None, db_path=None, agent=None):

        super().__init__(
            reference=reference,
            db_path=db_path
        )

        self.llm_agent = agent

    def _process_llm(self, text):

        # Existing safety, frustration and dialogue controls.
        result = super().process(text)

        status = result.get("status")

        if status not in {
            "waiting_confirmation",
            "waiting_laterality"
        }:

            return {
                **result,
                "llm_calls_this_turn": 0
            }

        state = self.router.dialogue.state

        if state.stage == "human_transfer_required":
            return result

        normalized = (
            state.normalized_request
            or state.original_request
        )

        if not normalized:
            return {
                **self._frustration_handoff(
                    "missing_normalized_request"
                ),
                "llm_calls_this_turn": 0
            }

        exam = state.exam or {}

        context = {
            "stage": (
                "exam_confirmation"
                if status == "waiting_confirmation"
                else "laterality_clarification"
            ),
            "exam_id": exam.get("exam_id"),
            "exam_name": exam.get("exam_name"),
            "laterality": state.laterality,
            "appointment_confirmed": False
        }

        calls = 0

        try:

            if self.llm_agent is None:
                self.llm_agent = GeminiAgent()

            before = self.llm_agent.calls

            generated = self.llm_agent.generate(
                normalized,
                context=context
            )

            calls = self.llm_agent.calls - before

            if calls != 1 or generated["status"] != "success":

                return {
                    **self._frustration_handoff(
                        "llm_unavailable"
                    ),
                    "llm_calls_this_turn": calls
                }

            data = generated["data"]

            translated = self.exam_adapter.translate(
                normalized
            )

            validation = revalidate_exam(
                translated,
                data,
                translate_en_to_fr=self.exam_adapter.translate
            )

            if status == "waiting_confirmation":

                validated_id = (
                    validation.get("exam") or {}
                ).get("exam_id")

                if (
                    validation["status"] != "validated"
                    or validated_id != exam.get("exam_id")
                ):

                    return {
                        **self._frustration_handoff(
                            "llm_exam_validation_failed"
                        ),
                        "llm_calls_this_turn": calls,
                        "llm_validation": validation
                    }

            elif validation["status"] != "clarification":

                return {
                    **self._frustration_handoff(
                        "llm_laterality_conflict"
                    ),
                    "llm_calls_this_turn": calls
                }

            # Do not expose unverified free-text generation.
            return {
                **result,
                "llm_data": data,
                "llm_status": "success",
                "llm_model": generated["model"],
                "llm_latency_ms": generated["latency_ms"],
                "llm_calls_this_turn": calls,
                "llm_validation": validation,
                "booking_authorized": False,
                "automatic_action_allowed": False
            }

        except Exception as error:

            return {
                **self._frustration_handoff(
                    "llm_integration_error"
                ),
                "error_type": type(error).__name__,
                "llm_calls_this_turn": calls
            }



    def _process_with_llm(self, text):

        from src.llm.response_renderer import render_response

        result = self._process_llm(text)
        state = self.router.dialogue.state

        language = (
            state.language
            or result.get("language")
            or "fr"
        )

        exam = state.exam or {}
        status = result.get("status", "")

        safe_response = render_response(
            result,
            language=language,
            exam_name=exam.get("exam_name")
        )

        result = {
            **result,
            "response": safe_response,
            "response_language": language,
            "response_source": "trusted_renderer"
        }

        # Safety and escalation always take priority.
        if (
            "handoff" in status
            or state.stage == "human_transfer_required"
            or status in {
                "waiting_safety_answer",
                "frustration_clarification",
                "resume_dialogue"
            }
        ):
            return result

        # Never make a second LLM call.
        if result.get("llm_calls_this_turn", 0) != 0:
            return result

        administrative_stages = {
            "slots_available",
            "waiting_final_confirmation",
            "appointment_booked",
            "appointment_already_booked",
            "booking_cancelled"
        }

        if status not in administrative_stages:
            return result

        calls = 0

        try:

            if self.llm_agent is None:
                self.llm_agent = GeminiAgent()

            before = self.llm_agent.calls

            # Only trusted, simulated administrative information.
            context = {
                "stage": status,
                "exam_id": exam.get("exam_id"),
                "exam_name": exam.get("exam_name"),
                "laterality": state.laterality,
                "appointment_confirmed": (
                    result.get("booking_completed") is True
                ),
                "reference_response": render_response(
                    result,
                    language="en",
                    exam_name=exam.get("exam_name")
                )
            }

            generated = self.llm_agent.generate(
                "Generate the administrative response for the current stage.",
                context=context
            )

            calls = self.llm_agent.calls - before

            result["llm_calls_this_turn"] = calls

            if calls == 1 and generated["status"] == "success":

                data = generated["data"]

                result["llm_status"] = "success"
                result["llm_latency_ms"] = generated["latency_ms"]
                result["llm_model"] = generated["model"]

                proposed = data.get("exam")
                expected = exam.get("exam_id")

                if proposed is not None and proposed != expected:
                    result["llm_status"] = "exam_conflict"
                else:
                    result["llm_data"] = data

            else:
                result["llm_status"] = "fallback"

        except Exception as error:

            result["llm_calls_this_turn"] = calls
            result["llm_status"] = "fallback"
            result["llm_error_type"] = type(error).__name__

        # The LLM cannot change a committed appointment,
        # safety decision or trusted patient response.
        return result



    def process(self, text):
        import time
        from src.monitoring.anonymous_logger import AnonymousLogger

        start = time.perf_counter()

        result = self._process_with_llm(text)

        elapsed = (time.perf_counter() - start) * 1000

        try:
            if getattr(self, "_anonymous_logger", None) is None:
                self._anonymous_logger = AnonymousLogger()

            self._anonymous_logger.record(result, elapsed)

            result["logging_status"] = "success"

        except Exception:
            result["logging_status"] = "unavailable"

        return result



    def _medical_scope_detected(self, text):
        import re
        import unicodedata

        if super()._medical_scope_detected(text):
            return True

        normalized = unicodedata.normalize("NFKD", text.lower())
        normalized = "".join(
            c for c in normalized
            if not unicodedata.combining(c)
        )

        patterns = [
            r"\bdiagnose\b",
            r"\bdiagnostic\b",
            r"\bdiagnostiquer\b",
            r"\bwhat disease do i have\b",
            r"\bwhat illness do i have\b",
            r"\bwhat medication should i take\b",
            r"\bwhat treatment should i take\b",
            r"\binterpret my (?:scan|results|mri)\b",
            r"\binterpreter mes resultats\b",
            r"\bquelle maladie ai-je\b",
            r"\bquel medicament dois-je prendre\b",
            r"\bquel traitement dois-je prendre\b",
            r"\bchneya el maradh\b",
            r"\bchneya maradhi\b",
            r"\bchneya eddwe\b",
            r"\bchneya dawa\b"
        ]

        return any(
            re.search(pattern, normalized)
            for pattern in patterns
        )
