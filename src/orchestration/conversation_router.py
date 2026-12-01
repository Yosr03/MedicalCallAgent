from src.orchestration.dialogue_manager import DialogueManager
from src.orchestration.intent_router import DialogueIntentRouter
from src.orchestration.confirmation_handler import handle_confirmation


class ConversationRouter:

    def __init__(self, dialogue=None, intent_router=None):
        self.dialogue = dialogue if dialogue is not None else DialogueManager()

        self.intent_router = (
            intent_router
            if intent_router is not None
            else DialogueIntentRouter(dialogue_manager=self.dialogue)
        )

        if self.intent_router.dialogue is not self.dialogue:
            raise ValueError(
                "The intent router must share the same DialogueManager."
            )

    def process(self, text):

        if not isinstance(text, str) or not text.strip():
            return {
                "status": "needs_clarification",
                "routes": [],
                "booking_authorized": False,
            }

        # Un transfert d'urgence deja declenche reste prioritaire.
        if self.dialogue.state.stage == "human_transfer_required":
            return {
                "status": "emergency_handoff",
                "routes": ["human_handoff"],
                "booking_authorized": False,
            }

        # Toujours verifier les urgences avant les intentions.
        if self.dialogue.check_emergency(text):
            return {
                "status": "emergency_handoff",
                "routes": ["human_handoff"],
                "booking_authorized": False,
            }

        # Une confirmation attendue passe avant une nouvelle classification.
        if self.dialogue.state.stage == "waiting_confirmation":
            result = handle_confirmation(self.dialogue, text)

            return {
                **result,
                "routes": ["exam_confirmation"],
                "dialogue_stage": self.dialogue.state.stage,
                "booking_authorized": False,
            }

        # Ne pas reclasser une confirmation deja acceptee
        # comme une nouvelle demande.
        if self.dialogue.state.stage == "exam_confirmed":
            return {
                "status": "exam_already_confirmed",
                "routes": ["appointment_next_step"],
                "dialogue_stage": self.dialogue.state.stage,
                "booking_authorized": False,
            }

        # Sinon, identifier les intentions.
        result = self.intent_router.route(text)

        return {
            **result,
            "dialogue_stage": self.dialogue.state.stage,
            "booking_authorized": False,
        }
