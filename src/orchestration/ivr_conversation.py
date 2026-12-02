from src.ivr.qualification import (
    get_ivr_message,
    qualify_ivr_choice
)


class IVRConversation:

    def __init__(self, agent=None, language="fr"):
        if agent is None:
            from src.orchestration.llm_appointment_conversation import (
                LLMAppointmentConversation
            )
            agent = LLMAppointmentConversation()

        self.agent = agent
        self.language = language
        self.branch = None

    def start(self):
        self.agent.router.dialogue.reset()
        self.agent.clarifier.pending_request = None
        self.branch = None

        return {
            "status": "waiting_ivr_choice",
            "response": get_ivr_message(self.language),
            "llm_calls_this_turn": 0,
            "booking_authorized": False
        }

    def process(self, text):

        if self.branch == "human_transfer":
            return self._handoff("previous_handoff")

        if self.branch is None:

            choice = qualify_ivr_choice(text)
            self.branch = choice["branch"]

            if self.branch == "human_transfer":
                return self._handoff(choice["reason"])

            prompts = {
                "new_appointment": {
                    "fr": "Quel examen souhaitez-vous reserver ?",
                    "en": "Which examination would you like to book?",
                    "arabizi": "Chneya el examen elli t7eb ta3mlou ?"
                },
                "existing_appointment": {
                    "fr": "Que souhaitez-vous faire concernant votre rendez-vous ?",
                    "en": "How can we help with your existing appointment?",
                    "arabizi": "Chneya t7eb ta3mel bel rendez-vous mte3ek ?"
                },
                "general_information": {
                    "fr": "Quelle information souhaitez-vous obtenir ?",
                    "en": "What information would you like?",
                    "arabizi": "Chneya t7eb ta3ref ?"
                }
            }

            messages = prompts[self.branch]

            return {
                "status": "ivr_qualified",
                "branch": self.branch,
                "response": messages.get(
                    self.language, messages["fr"]
                ),
                "llm_calls_this_turn": 0,
                "booking_authorized": False
            }

        result = self.agent.process(text)

        if self.agent.router.dialogue.state.stage == "human_transfer_required":
            self.branch = "human_transfer"

        return {
            **result,
            "ivr_branch": self.branch
        }

    def _handoff(self, reason):

        self.branch = "human_transfer"

        self.agent.router.dialogue.require_human_transfer(reason)

        messages = {
            "fr": "Votre demande necessite un agent humain.",
            "en": "Your request requires a human agent.",
            "arabizi": "Talbek yesta7a9 intervention mta3 agent."
        }

        return {
            "status": "human_handoff_requested",
            "branch": self.branch,
            "reason": reason,
            "response": messages.get(
                self.language, messages["fr"]
            ),
            "llm_calls_this_turn": 0,
            "booking_authorized": False,
            "booking_completed": False
        }
