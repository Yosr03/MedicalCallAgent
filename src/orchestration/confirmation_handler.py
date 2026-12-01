from src.orchestration.confirmation_interpreter import (
    interpret_confirmation
)


def handle_confirmation(dialogue, patient_text):

    # Une urgence est prioritaire sur toute confirmation.
    if dialogue.check_emergency(patient_text):
        return {
            "status": "emergency_handoff",
            "message": "Emergency detected. Human assistance required.",
            "booking_authorized": False,
        }

    if dialogue.state.stage == "human_transfer_required":
        return {
            "status": "emergency_handoff",
            "message": "Human assistance required.",
            "booking_authorized": False,
        }

    if dialogue.state.stage != "waiting_confirmation":
        return {
            "status": "not_waiting_confirmation",
            "message": "No examination is awaiting confirmation.",
            "booking_authorized": False,
        }

    result = interpret_confirmation(patient_text)
    decision = result["decision"]

    if decision == "confirmed":
        accepted = dialogue.confirm_exam()

        return {
            "status": "exam_confirmed" if accepted else "confirmation_failed",
            "message": (
                "Examination confirmed. No appointment has been booked."
                if accepted else
                "Confirmation could not be completed."
            ),
            "booking_authorized": False,
        }

    if decision == "rejected":
        dialogue.reject_exam()

        return {
            "status": "exam_rejected",
            "message": "Examination rejected. Please specify the correct exam.",
            "booking_authorized": False,
        }

    return {
        "status": "needs_clarification",
        "message": "Please confirm or reject the proposed examination.",
        "booking_authorized": False,
    }
