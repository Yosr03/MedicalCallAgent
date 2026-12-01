from src.orchestration.conversation_router_v2 import ConversationRouterV2
from src.multilingual.english_exam_adapter import EnglishExamAdapter


class ExamConversationRouterV2:

    def __init__(self):
        self.router = ConversationRouterV2()
        self.exam_adapter = EnglishExamAdapter()

    def process(self, text):

        result = self.router.process(text)
        status = result.get("status")

        # La demande de transfert reste bloquante.
        if self.router.dialogue.state.stage == "human_transfer_required":
            return {
                **result,
                "booking_authorized": False,
            }

        # Si le patient change d'examen, relancer le matching
        # sur sa nouvelle phrase.
        if status == "exam_change_requested":
            exam_result = self.exam_adapter.process(
                result["new_exam_text"],
                dialogue=self.router.dialogue,
            )

            return {
                **exam_result,
                "routes": ["exam_matching"],
                "booking_authorized": False,
            }

        # Les confirmations et clarifications sont traitees
        # par le routeur conversationnel.
        if status in {
            "exam_confirmed",
            "exam_rejected",
            "needs_clarification",
            "exam_already_confirmed",
            "human_handoff_requested",
            "emergency_handoff",
        }:
            return result

        # Une nouvelle demande de rendez-vous peut lancer
        # la reconnaissance automatique de l'examen.
        if (
            self.router.dialogue.state.stage == "waiting_request"
            and result.get("intents") == ["book_appointment"]
            and "booking_flow" in result.get("routes", [])
        ):
            exam_result = self.exam_adapter.process(
                text,
                dialogue=self.router.dialogue,
            )

            return {
                **exam_result,
                "routes": ["booking_flow", "exam_matching"],
                "booking_authorized": False,
            }

        return {
            **result,
            "booking_authorized": False,
        }
