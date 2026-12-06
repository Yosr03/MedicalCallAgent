
import re
from datetime import datetime

from src.orchestration.administrative_dialogue import normalize
from src.appointment.availability import search_dynamic_availability
from src.exam_matching.decision import decide_match


def detect_availability_request(text):

    value = normalize(text)

    if re.search(
        r"\b(?:annuler|modifier|deplacer|reporter|"
        r"reserver|prendre rendez-vous|"
        r"prendre un rendez-vous)\b",
        value
    ):
        return False

    return bool(re.search(
        r"\b(?:disponibilites?|creneaux? disponibles?|"
        r"places? disponibles?|creneaux? libres?)\b",
        value
    ))


class AvailabilityDialogue:

    def __init__(self, db_path=None, reference=None):
        self.db_path = db_path
        self.reference = reference
        self.stage = None
        self.exam = None
        self.request = ""
        self.attempts = 0

    def response(self, status, message, **extra):

        return {
            "status": status,
            "response": message,
            "response_language": "fr",
            "availability_response": True,
            "booking_authorized": False,
            "booking_completed": False,
            "automatic_action_allowed": False,
            "llm_calls_this_turn": 0,
            **extra
        }

    def reset(self):
        self.stage = None
        self.exam = None
        self.request = ""
        self.attempts = 0

    def process(self, text):

        if self.stage is None:

            if not detect_availability_request(text):
                return None

            self.request = text
            self.stage = "exam"

        if self.stage == "exam":

            match = decide_match(text)

            if match["status"] != "matched":

                self.attempts += 1

                if self.attempts >= 3:
                    self.reset()

                    return self.response(
                        "availability_handoff",
                        "Le secretariat pourra vous aider."
                    )

                return self.response(
                    "availability_waiting_exam",
                    "Pour quel examen souhaitez-vous "
                    "connaitre les disponibilites ?"
                )

            self.exam = match["exam"]
            self.attempts = 0

            if text != self.request:
                self.request += " " + text

        elif self.stage == "date":
            self.request = text

        result = search_dynamic_availability(
            self.exam["exam_id"],
            self.request,
            reference=self.reference,
            db_path=self.db_path,
            limit=3
        )

        if result["status"] == "needs_clarification":

            self.stage = "date"
            self.attempts += 1

            if self.attempts >= 3:
                self.reset()
                return self.response(
                    "availability_handoff",
                    "Le secretariat pourra vous aider."
                )

            return self.response(
                "availability_waiting_date",
                "Pour quelle date souhaitez-vous "
                "consulter les disponibilites ?"
            )

        if result["status"] == "availability_unavailable":

            self.reset()

            return self.response(
                "availability_handoff",
                "L'agenda est momentanement indisponible."
            )

        if not result["slots"]:

            self.stage = "date"
            self.attempts += 1

            if self.attempts >= 3:
                self.reset()
                return self.response(
                    "availability_handoff",
                    "Le secretariat pourra vous aider."
                )

            return self.response(
                "availability_waiting_date",
                "Aucun creneau disponible pour cette periode. "
                "Souhaitez-vous consulter une autre date ?"
            )

        options = []

        for slot in result["slots"]:

            dt = datetime.fromisoformat(
                slot["start_time"]
            )

            options.append(
                dt.strftime("%d/%m/%Y a %Hh%M")
            )

        message = (
            "Voici les prochains creneaux disponibles "
            "pour votre examen : "
            + " ; ".join(options)
            + ". Aucun rendez-vous n'a ete reserve."
        )

        self.reset()

        return self.response(
            "availability_answered",
            message,
            available_slots=result["slots"]
        )
