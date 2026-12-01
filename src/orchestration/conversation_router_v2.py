from src.orchestration.conversation_router import ConversationRouter
from src.orchestration.confirmation_interruptions import (
    detect_confirmation_interruption
)


class ConversationRouterV2(ConversationRouter):

    def process(self, text):

        if not isinstance(text, str) or not text.strip():
            return {
                "status": "needs_clarification",
                "routes": [],
                "booking_authorized": False,
            }

        # Les urgences restent prioritaires.
        if self.dialogue.state.stage == "human_transfer_required":
            return {
                "status": "emergency_handoff",
                "routes": ["human_handoff"],
                "booking_authorized": False,
            }

        if self.dialogue.check_emergency(text):
            return {
                "status": "emergency_handoff",
                "routes": ["human_handoff"],
                "booking_authorized": False,
            }

        if self.dialogue.state.stage == "waiting_confirmation":

            interruption = detect_confirmation_interruption(text)
            action = interruption["action"]

            if action == "human_handoff":
                self.dialogue.state.stage = "human_transfer_required"
                self.dialogue.state.exam = {}
                self.dialogue.state.laterality = None
                self.dialogue.state.confirmed = False

                return {
                    "status": "human_handoff_requested",
                    "routes": ["human_handoff"],
                    "dialogue_stage": self.dialogue.state.stage,
                    "booking_authorized": False,
                }

            if action == "change_exam":
                self.dialogue.reject_exam()

                return {
                    "status": "exam_change_requested",
                    "routes": ["exam_matching"],
                    "new_exam_text": text,
                    "dialogue_stage": self.dialogue.state.stage,
                    "booking_authorized": False,
                }

        # Confirmation, refus et clarification :
        # reutiliser le routeur existant.
        return super().process(text)
