from src.orchestration.conversation_router import ConversationRouter
from src.multilingual.english_exam_adapter import EnglishExamAdapter


class ExamConversationRouter:

    def __init__(self):
        self.router = ConversationRouter()
        self.exam_adapter = EnglishExamAdapter()

    def process(self, text):

        # Les urgences et confirmations passent d'abord
        # par le routeur conversationnel.
        result = self.router.process(text)

        if result["status"] in {
            "emergency_handoff",
            "exam_confirmed",
            "exam_rejected",
            "needs_clarification",
            "exam_already_confirmed",
        }:
            return result

        # Si une confirmation est attendue, ne pas relancer
        # la reconnaissance d'examen.
        if self.router.dialogue.state.stage != "waiting_request":
            return result

        # Le parcours automatique est limite aux demandes
        # de nouveau rendez-vous classees en anglais.
        if "booking_flow" not in result.get("routes", []):
            return result

        # Ne pas traiter automatiquement une demande multi-intentions.
        if result.get("intents") != ["book_appointment"]:
            return {
                **result,
                "status": "needs_clarification",
                "booking_authorized": False,
            }

        exam_result = self.exam_adapter.process(
            text,
            dialogue=self.router.dialogue,
        )

        return {
            **exam_result,
            "routes": ["booking_flow", "exam_matching"],
            "intents": result.get("intents", []),
            "booking_authorized": False,
        }
