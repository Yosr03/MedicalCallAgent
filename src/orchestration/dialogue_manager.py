
from dataclasses import dataclass, field
from src.safety.multilingual_emergency import detect_multilingual_emergency

@dataclass
class DialogueState:
    stage: str = "waiting_request"
    original_request: str = ""
    exam: dict = field(default_factory=dict)
    laterality: str | None = None
    confirmed: bool = False
    language: str | None = None
    handoff_reason: str | None = None
    pending_intents: list = field(default_factory=list)
    pending_tasks: list = field(default_factory=list)
    normalized_request: str = ""
    patient_request: str = ''


class DialogueManager:

    def __init__(self):
        self.state = DialogueState()

    def get_state(self):
        return self.state

    
    def set_exam(self, patient_text, result):
        # Une urgence bloque toute nouvelle sélection d'examen.
        if self.state.stage == "human_transfer_required":
            return False

        if result.get("status") != "matched":
            return False

        if not result.get("exam"):
            return False

        self.state.original_request = patient_text
        self.state.exam = result["exam"].copy()
        self.state.laterality = result.get("laterality")
        self.state.stage = "waiting_confirmation"
        self.state.confirmed = False

        return True

    def confirm_exam(self):
        # Une urgence interdit toute confirmation.
        if self.state.stage == "human_transfer_required":
            return False

        if self.state.stage != "waiting_confirmation":
            return False

        if not self.state.exam:
            return False

        self.state.confirmed = True
        self.state.stage = "exam_confirmed"

        return True


    def reject_exam(self):
        if self.state.stage == "human_transfer_required":
            return False

        self.state.exam = {}
        self.state.laterality = None
        self.state.confirmed = False
        self.state.stage = "waiting_request"

    def reset(self):
        self.state = DialogueState()

    
    def require_human_transfer(self, reason):

        self.state.stage = "human_transfer_required"
        self.state.handoff_reason = reason

        self.state.exam = {}
        self.state.laterality = None
        self.state.confirmed = False

        self.state.pending_intents.clear()
        self.state.pending_tasks.clear()

        self.state.normalized_request = ""
        self.state.patient_request = ""
        self.state.original_request = ""

        return True


    def check_emergency(self, patient_text):
        result = detect_multilingual_emergency(patient_text)

        if result["emergency_detected"]:
            return self.require_human_transfer(
                "emergency"
            )

        return False

