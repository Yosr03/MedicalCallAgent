
import json
import math
from pathlib import Path
from datetime import datetime, timezone
from threading import Lock


ALLOWED_STATUSES = {
    "waiting_confirmation",
    "waiting_laterality",
    "slots_available",
    "no_slots_available",
    "waiting_slot_selection",
    "waiting_safety_answer",
    "waiting_final_confirmation",
    "appointment_booked",
    "appointment_already_booked",
    "booking_cancelled",
    "faq_answered",
    "needs_clarification",
    "clarification",
    "confirmation_required",
    "human_handoff_requested",
    "human_transfer_required",
    "emergency_handoff",
    "frustration_clarification",
    "resume_dialogue",
    "llm_error"
}


class AnonymousLogger:

    def __init__(self, path="logs/anonymous_dialogue.jsonl"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = Lock()

    def record(self, result, latency_ms):

        status = result.get("status")

        if status not in ALLOWED_STATUSES:
            status = "other"

        language = result.get("response_language")

        if language not in {"fr", "en", "arabizi"}:
            language = "unknown"

        calls = result.get("llm_calls_this_turn", 0)

        if type(calls) is not int or calls < 0:
            calls = 0

        frustration = result.get("frustration") or {}

        score = frustration.get("score")

        if (
            type(score) not in {int, float}
            or not math.isfinite(score)
            or not 0 <= score <= 1
        ):
            score = None

        if (
            type(latency_ms) not in {int, float}
            or not math.isfinite(latency_ms)
            or latency_ms < 0
        ):
            latency_ms = None

        event = {
            "date": datetime.now(timezone.utc).date().isoformat(),
            "status": status,
            "language": language,
            "latency_ms": (
                round(latency_ms, 2)
                if latency_ms is not None else None
            ),
            "llm_calls": calls,
            "frustration_score": (
                round(score, 4)
                if score is not None else None
            ),
            "human_transfer": status in {
                "human_handoff_requested",
                "human_transfer_required",
                "emergency_handoff"
            },
            "booking_completed": (
                result.get("booking_completed") is True
            )
        }

        with self.lock:
            with self.path.open("a", encoding="utf-8") as file:
                file.write(json.dumps(
                    event,
                    ensure_ascii=False,
                    allow_nan=False
                ) + "\n")

        return event
