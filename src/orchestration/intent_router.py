from src.ivr.safe_multi_intent_classifier import (
    SafeMultiIntentClassifier
)
from src.orchestration.dialogue_manager import DialogueManager


ROUTES = {
    "book_appointment": "booking_flow",
    "cancel_appointment": "cancellation_flow",
    "reschedule_appointment": "rescheduling_flow",
    "ask_information": "faq_flow",
    "human_transfer": "human_handoff",
}


class DialogueIntentRouter:

    def __init__(self, dialogue_manager=None, classifier=None):
        self.dialogue = dialogue_manager or DialogueManager()
        self.classifier = classifier or SafeMultiIntentClassifier()

    def route(self, text):
        # Un transfert d'urgence deja demande reste prioritaire.
        if self.dialogue.state.stage == "human_transfer_required":
            return {
                "intents": ["emergency"],
                "routes": ["human_handoff"],
                "status": "emergency_handoff",
                "automatic_action_allowed": False,
            }

        # Controle d'urgence avant toute autre decision.
        if self.dialogue.check_emergency(text):
            return {
                "intents": ["emergency"],
                "routes": ["human_handoff"],
                "status": "emergency_handoff",
                "automatic_action_allowed": False,
            }

        result = self.classifier.predict(text)

        if result["status"] == "emergency_handoff":
            # PERSISTENT_ML_EMERGENCY_HANDOFF
            state = self.dialogue.state
            state.stage = "human_transfer_required"
            state.exam = {}
            state.laterality = None
            state.confirmed = False
            state.handoff_reason = "emergency"

            return {
                "intents": ["emergency"],
                "routes": ["human_handoff"],
                "status": "emergency_handoff",
                "automatic_action_allowed": False,
            }

        intents = result["intents"]

        routes = [
            ROUTES[intent]
            for intent in intents
            if intent in ROUTES
        ]

        return {
            "intents": intents,
            "routes": routes,
            "status": result["status"],
            "automatic_action_allowed": False,
            "requires_confirmation": result.get(
                "requires_confirmation", False
            ),
        }
