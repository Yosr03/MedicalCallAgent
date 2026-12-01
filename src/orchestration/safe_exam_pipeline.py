from src.multilingual.medical_consistency import (
    check_medical_consistency
)
from src.exam_matching.decision import decide_match
from src.orchestration.dialogue_manager import DialogueManager
from src.safety.multilingual_emergency import (
    detect_multilingual_emergency
)


def process_english_exam(original, translated, dialogue=None):
    manager = dialogue if dialogue is not None else DialogueManager()

    # Priorite absolue aux urgences sur le texte original.
    if manager.check_emergency(original):
        return {
            "status": "emergency_handoff",
            "exam": None,
            "dialogue_stage": manager.state.stage,
            "booking_authorized": False,
        }

    # Ne pas contourner un transfert deja requis.
    if manager.state.stage == "human_transfer_required":
        return {
            "status": "emergency_handoff",
            "exam": None,
            "dialogue_stage": manager.state.stage,
            "booking_authorized": False,
        }

    # Verification supplementaire sur la traduction.
    if manager.check_emergency(translated):
        return {
            "status": "emergency_handoff",
            "exam": None,
            "dialogue_stage": manager.state.stage,
            "booking_authorized": False,
        }

    consistency = check_medical_consistency(original, translated)

    if consistency["requires_clarification"]:
        return {
            "status": "clarification",
            "reason": "Translation consistency check failed",
            "consistency": consistency,
            "exam": None,
            "dialogue_stage": manager.state.stage,
            "booking_authorized": False,
        }

    match = decide_match(translated)

    accepted = manager.set_exam(original, match)

    return {
        "status": (
            "waiting_confirmation"
            if accepted
            else "clarification"
        ),
        "reason": None if accepted else match.get("reason"),
        "exam": manager.state.exam.copy() if accepted else None,
        "laterality": manager.state.laterality,
        "consistency": consistency,
        "dialogue_stage": manager.state.stage,
        "booking_authorized": False,
    }
