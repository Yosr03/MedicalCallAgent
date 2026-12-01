from src.orchestration.exam_conversation_router_v3 import (
    ExamConversationRouterV3
)
from src.appointment.availability import (
    search_dynamic_availability
)


class AppointmentConversation(ExamConversationRouterV3):

    def __init__(self, reference=None, db_path=None):
        super().__init__(
            multilingual=True,
            rag_enabled=True,
            multi_intent_enabled=True,
        )
        self.reference = reference
        self.db_path = db_path
        self.available_slots = []

    def process(self, text):

        # Always execute the existing safety and dialogue flow first.
        result = super().process(text)
        state = self.router.dialogue.state

        self.available_slots = []

        result["booking_authorized"] = False
        result["automatic_action_allowed"] = False

        if state.stage == "human_transfer_required":
            return result

        # Search only after explicit examination confirmation.
        if result.get("status") != "exam_confirmed":
            return result

        if not state.confirmed or state.stage != "exam_confirmed":
            return result

        tasks = [
            task for task in state.pending_tasks
            if task.get("intent") == "book_appointment"
        ]

        if len(tasks) != 1 or any(
            task.get("intent") in {
                "cancel_appointment",
                "reschedule_appointment",
            }
            for task in state.pending_tasks
        ):
            return {
                **result,
                "status": "needs_clarification",
                "reason": "unresolved_booking_context",
            }

        exam_id = state.exam.get("exam_id")
        request = tasks[0].get("request")

        if not exam_id or not request:
            return {
                **result,
                "status": "needs_clarification",
                "reason": "missing_booking_context",
            }

        availability = search_dynamic_availability(
            exam_id=exam_id,
            request=request,
            reference=self.reference,
            limit=3,
            db_path=self.db_path,
        )

        self.available_slots = availability["slots"]

        return {
            **result,
            "status": availability["status"],
            "reason": availability["reason"],
            "exam": state.exam.copy(),
            "exam_confirmed": True,
            "availability": availability,
            "available_slots": self.available_slots.copy(),
            "booking_authorized": False,
            "automatic_action_allowed": False,
        }
