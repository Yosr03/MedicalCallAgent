
from time import perf_counter

from src.rag.guarded_faq_retriever import (
    GuardedFAQRetriever
)


class FAQTaskHandler:

    def __init__(self):
        self.retriever = GuardedFAQRetriever()

    def process(self, router, result):

        start = perf_counter()

        state = router.router.dialogue.state

        if state.stage == "human_transfer_required":
            return result

        if result.get("status") not in {
            "classified",
            "confirmation_required",
            "faq_pending",
            "waiting_confirmation",
            "waiting_laterality",
            "clarification",
        }:
            return result

        tasks = [
            task for task in state.pending_tasks
            if task.get("intent") == "ask_information"
            and task.get("status") == "pending"
        ]

        if not tasks:
            return result

        responses = []

        for task in tasks:

            question = task.get("request", "")

            mixed = any(
                other.get("intent") != "ask_information"
                and other.get("request") == question
                for other in state.pending_tasks
            )

            # Never retrieve from an entire mixed request.
            if mixed:

                responses.append({
                    "status": "needs_clarification",
                    "reason": "mixed_request_requires_separation",
                    "source": None,
                    "answer": None,
                    "booking_authorized": False,
                    "automatic_action_allowed": False,
                })

                continue

            document = task.pop("_validated_faq", None)

            if document is None:
                document = self.retriever.retrieve(question)

            status = document["status"]

            if status == "emergency_handoff":
                return router._handoff("emergency")

            if status == "human_transfer":

                reason = document.get("reason")

                handoff = router._handoff(
                    reason or "faq_outside_scope"
                )

                return {
                    **handoff,
                    "faq_results": [document],
                }

            if status == "answered":

                task["status"] = "answered"
                task["source"] = document["source"]

                responses.append(document)

            elif status == "availability_required":

                task["status"] = "availability_required"
                task["route"] = "availability_flow"

                responses.append(document)

            else:

                responses.append(document)

        # Remove completed FAQ tasks from the pending queue.
        state.pending_tasks = [
            task for task in state.pending_tasks
            if task.get("status") != "answered"
        ]

        state.pending_intents = list(dict.fromkeys(
            task["intent"]
            for task in state.pending_tasks
        ))

        output = {
            **result,
            **router._context_metadata(),
            "faq_results": responses,
            "faq_latency_ms": round(
                (perf_counter() - start) * 1000,
                3
            ),
        }

        if responses:

            statuses = {
                response["status"]
                for response in responses
            }

            if statuses == {"answered"}:

                output["status"] = "faq_answered"

            elif "availability_required" in statuses:

                output["status"] = "availability_required"

            else:

                output["status"] = "needs_clarification"

        if result.get("separation_status") == "separated":

            output["faq_status"] = output.get("status")

            if result.get("status") in {
                "waiting_confirmation",
                "waiting_laterality",
                "clarification",
                "confirmation_required",
            }:

                output["status"] = result["status"]

        output["resume_stage"] = (
            "waiting_laterality"
            if router.clarifier.pending_request is not None
            else state.stage
        )

        output["booking_authorized"] = False
        output["automatic_action_allowed"] = False

        return output
