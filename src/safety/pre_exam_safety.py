import unicodedata

# Simulated questionnaire for the academic prototype.
QUESTIONS = [
    {
        "id": "SAF001",
        "fr": "Portez-vous un stimulateur cardiaque ?",
        "en": "Do you have a pacemaker?",
        "arabizi": "3andek pacemaker ?",
    },
]

POSITIVE = {
    "yes", "yes i do", "oui", "oui j'en ai un",
    "ey", "eh", "na3am", "ey 3andi",
}

NEGATIVE = {
    "no", "no i don't", "no i do not",
    "non", "non je n'en ai pas",
    "le", "la", "le ma3andich",
}


def interpret_safety_answer(text):
    if not isinstance(text, str):
        return "unclear"

    normalized = "".join(
        c for c in unicodedata.normalize(
            "NFKD", text.casefold()
        )
        if not unicodedata.combining(c)
    )

    normalized = normalized.replace("\u2019", "'")
    normalized = " ".join(
        normalized.strip().rstrip(".!?").split()
    )

    if normalized in POSITIVE:
        return "positive"

    if normalized in NEGATIVE:
        return "negative"

    return "unclear"


class PreExamSafety:
    def __init__(self, language="fr"):
        self.language = (
            language if language in {"fr", "en", "arabizi"}
            else "fr"
        )
        self.index = 0
        self.status = "not_started"
        self.clarifications = 0

    def result(self, reason=None):
        question = None

        if self.status == "waiting_safety_answer":
            question = QUESTIONS[self.index][self.language]

        return {
            "status": self.status,
            "reason": reason,
            "question": question,
            "question_index": self.index,
            "questionnaire_completed": (
                self.status == "safety_script_completed"
            ),
            "booking_authorized": False,
            "automatic_action_allowed": False,
        }

    def start(self):
        if self.status == "not_started":
            self.status = "waiting_safety_answer"

        return self.result()

    def process(self, text):
        if self.status != "waiting_safety_answer":
            return self.result()

        decision = interpret_safety_answer(text)

        if decision == "positive":
            self.status = "human_transfer_required"
            return self.result("positive_safety_answer")

        if decision == "unclear":
            self.clarifications += 1

            if self.clarifications >= 2:
                self.status = "human_transfer_required"
                return self.result("ambiguous_safety_answer")

            return self.result("clarification_required")

        self.index += 1
        self.clarifications = 0

        if self.index >= len(QUESTIONS):
            self.status = "safety_script_completed"

        return self.result()
