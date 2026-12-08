
import re
import unicodedata
import sqlite3

from datetime import datetime
from pathlib import Path
from contextlib import closing

from src.appointment.database import DB_PATH
from src.appointment.patient_lookup import identify_appointment
from src.appointment.appointment_management import manage_appointment
from src.appointment.availability import search_dynamic_availability
from src.appointment.temporal_constraints import extract_temporal_constraints
from src.appointment.slot_selection import select_multilingual_slot
from src.exam_matching.decision import decide_match
from src.orchestration.confirmation_interpreter import interpret_confirmation


def normalize(text):
    return " ".join(
        "".join(
            c for c in unicodedata.normalize("NFKD", text.casefold())
            if not unicodedata.combining(c)
        ).replace("\u2019", "'").split()
    )


def _detect_action_french(text):
    value = normalize(text).strip(".! ")

    explicit_cancel = {
        "annuler mon rdv",
        "je veux annuler mon rdv",
        "je voudrais annuler mon rdv",
        "je souhaite annuler mon rdv",
        "je voudrais annuler le rendez-vous",
        "je voudrais annuler mon rendez-vous confirme",
        "je veux annuler mon rendez-vous confirme",
        "je voudrais annuler le rendez-vous que je viens de prendre",
        "je veux annuler le rendez-vous que je viens de prendre",
        "finalement je voudrais annuler mon rendez-vous",
        "finalement je veux annuler mon rendez-vous"
    }

    if value in explicit_cancel:
        return "cancel"

    match = re.fullmatch(
        r"(?:(?:bonjour|bonsoir)[, ]+)?"
        r"(?:(?:je veux|je souhaite|je voudrais|"
        r"j'aimerais|je dois|je peux|puis-je)\s+)?"
        r"(annuler|modifier|deplacer|reporter|reprogrammer)"
        r"(?:\s+(?:mon|le|un|ce)\s+rendez[- ]vous)?"
        r"(?:\s+s'il vous plait)?",
        value
    )

    if not match:
        return None

    return (
        "cancel" if match.group(1) == "annuler"
        else "reschedule"
    )

def detect_action(text):
    if not isinstance(text, str):
        return None

    action = _detect_action_french(text)

    if action is not None:
        return action

    value = normalize(text).strip(".! ")

    if "?" in value:
        return None

    match = re.fullmatch(
        r"(?:(?:hello|hi)[, ]+)?"
        r"(?:(?:i would like to|i want to|"
        r"i need to|i wish to|please)\s+)?"
        r"(cancel|reschedule|change|move|postpone)"
        r"\s+(?:my|the|this)\s+"
        r"(?:confirmed\s+)?appointment"
        r"(?:\s+(?:i just booked|please))?",
        value
    )

    if not match:
        return None

    return (
        "cancel"
        if match.group(1) == "cancel"
        else "reschedule"
    )




_ADMIN_EN_RESPONSES = {'Bien sur. Quel est votre nom et votre prenom ?': 'Of course. What is your first and last name?', 'Pouvez-vous preciser votre nom et votre prenom ?': 'Could you clarify your first and last name?', 'Merci. Quel age avez-vous ?': 'Thank you. How old are you?', 'Pouvez-vous preciser votre age ?': 'Could you clarify your age?', 'Pour quel examen avez-vous pris rendez-vous ?': 'Which examination did you book?', "Pouvez-vous preciser le type d'examen et la partie du corps ?": 'Could you specify the examination and the body region?', 'Quelle est la date de votre rendez-vous actuel ?': 'What is the date of your current appointment?', 'Indiquez une date precise, par exemple le 4 decembre, ou au format annee-mois-jour.': 'Please provide an exact date in year-month-day format.', 'Je ne peux pas identifier votre rendez-vous avec certitude. Le secretariat pourra vous aider.': 'I cannot identify your appointment with certainty. Our reception team can help you.', 'Pour quelle nouvelle date souhaitez-vous deplacer votre rendez-vous ?': 'What new date would you prefer for your appointment?', "L'agenda est indisponible. Votre rendez-vous actuel est conserve.": 'The appointment schedule is unavailable. Your current appointment remains unchanged.', 'Pouvez-vous preciser la date souhaitee ?': 'Could you clarify your preferred date?', 'Aucun nouveau creneau disponible pour cette periode. Quelle autre date vous conviendrait ?': 'There are no available appointments during that period. What other date would suit you?', 'Veuillez choisir une des options proposees.': 'Please choose one of the available options.', "D'accord. Votre rendez-vous reste inchange.": 'Understood. Your appointment remains unchanged.', 'Confirmez-vous cette operation ? Repondez par oui ou non.': 'Do you confirm this operation? Please answer yes or no.', 'Votre rendez-vous a bien ete annule.': 'Your appointment has been cancelled.', 'Votre rendez-vous a bien ete modifie.': 'Your appointment has been rescheduled.', 'Je vais vous orienter vers le secretariat.': 'I will transfer you to our reception team.', "La modification n'a pas pu etre effectuee. Aucune modification supplementaire n'a ete appliquee.": 'The operation could not be completed. No additional changes were applied.'}



def normalize_admin_date(text, reference):
    import re
    import unicodedata
    from datetime import datetime

    value = unicodedata.normalize("NFKD", text.casefold())
    value = "".join(
        c for c in value
        if not unicodedata.combining(c)
    )
    value = value.replace("\u2019", "'")
    value = " ".join(value.strip(" .!?").split())

    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return datetime.fromisoformat(value).date().isoformat()
        except ValueError:
            return text

    relative = {
        "today": "aujourd'hui",
        "tomorrow": "demain",
        "the day after tomorrow": "apres-demain"
    }

    if value in relative:
        return relative[value]

    prefixes = [
        "mon rendez-vous est prevu",
        "mon rendez vous est prevu",
        "mon rendez-vous est",
        "mon rendez vous est",
        "mon rendez-vous etait",
        "mon rendez vous etait",
        "my appointment is scheduled for",
        "my appointment is",
        "my appointment was",
        "c'est",
        "it is",
        "it was"
    ]

    for prefix in prefixes:
        if value.startswith(prefix + " "):
            value = value[len(prefix):].strip()
            break

    value = value.replace("-", " ").replace(",", " ")
    tokens = value.split()

    weekdays = {
        "lundi", "mardi", "mercredi", "jeudi",
        "vendredi", "samedi", "dimanche",
        "monday", "tuesday", "wednesday",
        "thursday", "friday", "saturday", "sunday"
    }

    while tokens and (
        tokens[0] in {"le", "on", "the"}
        or tokens[0] in weekdays
    ):
        tokens.pop(0)

    french_months = (
        "janvier", "fevrier", "mars", "avril",
        "mai", "juin", "juillet", "aout",
        "septembre", "octobre", "novembre", "decembre"
    )

    english_months = (
        "january", "february", "march", "april",
        "may", "june", "july", "august",
        "september", "october", "november", "december"
    )

    months = {
        month: number
        for names in (french_months, english_months)
        for number, month in enumerate(names, 1)
    }

    french_days = (
        "premier", "deux", "trois", "quatre",
        "cinq", "six", "sept", "huit", "neuf",
        "dix", "onze", "douze", "treize",
        "quatorze", "quinze", "seize",
        "dix sept", "dix huit", "dix neuf",
        "vingt", "vingt et un", "vingt deux",
        "vingt trois", "vingt quatre", "vingt cinq",
        "vingt six", "vingt sept", "vingt huit",
        "vingt neuf", "trente", "trente et un"
    )

    english_days = (
        "first", "second", "third", "fourth",
        "fifth", "sixth", "seventh", "eighth",
        "ninth", "tenth", "eleventh", "twelfth",
        "thirteenth", "fourteenth", "fifteenth",
        "sixteenth", "seventeenth", "eighteenth",
        "nineteenth", "twentieth", "twenty first",
        "twenty second", "twenty third",
        "twenty fourth", "twenty fifth",
        "twenty sixth", "twenty seventh",
        "twenty eighth", "twenty ninth",
        "thirtieth", "thirty first"
    )

    days = {"un": 1}

    for names in (french_days, english_days):
        for number, name in enumerate(names, 1):
            days[name] = number

    year = reference.year

    if tokens and re.fullmatch(r"\d{4}", tokens[-1]):
        year = int(tokens.pop())

    positions = [
        i for i, token in enumerate(tokens)
        if token in months
    ]

    if len(positions) != 1:
        return text

    index = positions[0]
    month = months[tokens[index]]

    if index == 0:
        day_tokens = tokens[1:]
    elif index == len(tokens) - 1:
        day_tokens = tokens[:index]
    else:
        return text

    if day_tokens and day_tokens[-1] == "of":
        day_tokens.pop()

    if day_tokens and day_tokens[0] == "the":
        day_tokens.pop(0)

    day_text = " ".join(day_tokens)

    numeric = re.fullmatch(
        r"(\d{1,2})(?:er|st|nd|rd|th)?",
        day_text
    )

    day = (
        int(numeric.group(1))
        if numeric else days.get(day_text)
    )

    if day is None:
        return text

    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return text


class AdministrativeDialogue:

    def __init__(self, db_path=None, reference=None):
        self.db_path = Path(db_path or DB_PATH)
        self.reference = reference
        self.language = 'fr'
        self.reset()

    def reset(self):
        self.stage = None
        self.action = None
        self.name = None
        self.age = None
        self.exam_id = None
        self.exam_name = None
        self.appointment = None
        self.slots = []
        self.selected = None
        self.attempts = 0
        self.lookup_attempts = 0

    def response(self, status, message, **extra):
        if self.language == "en":
            message = _ADMIN_EN_RESPONSES.get(message, message)

            if message.startswith(
                "Confirmez-vous l'annulation de votre rendez-vous "
            ):
                details = message.removeprefix(
                    "Confirmez-vous l'annulation de votre rendez-vous "
                ).rstrip(" ?")

                message = (
                    "Do you confirm cancellation of your appointment: "
                    + details + "?"
                )

            elif message.startswith("Voici les disponibilites. "):
                message = message.replace(
                    "Voici les disponibilites. ",
                    "Here are the available appointments. ",
                    1
                ).replace(
                    " Quelle option preferez-vous ?",
                    " Which option would you prefer?"
                )

            elif message.startswith("Votre rendez-vous du "):
                message = message.replace(
                    "Votre rendez-vous du ",
                    "Your appointment on ",
                    1
                ).replace(
                    " sera deplace au ",
                    " will be rescheduled to "
                ).replace(
                    "Confirmez-vous cette modification ?",
                    "Do you confirm this change?"
                )

        return {
            "status": status,
            "response": message,
            "response_language": self.language,
            "administrative_response": True,
            "booking_authorized": False,
            "booking_completed": False,
            "automatic_action_allowed": False,
            "llm_calls_this_turn": 0,
            **extra
        }

    def ask(self, stage, message):
        self.stage = stage
        self.attempts = 0
        return self.response(
            "admin_waiting_" + stage, message
        )

    def fail(self, message):
        self.attempts += 1

        if self.attempts >= 2:
            self.reset()
            return self.response(
                "admin_handoff",
                "Je vais vous orienter vers le secretariat.",
                reason="administrative_clarification_failed"
            )

        return self.response(
            "admin_waiting_" + self.stage, message
        )

    def format_slot(self, slot):
        from src.llm.response_renderer import format_slot_time
        return format_slot_time(
            slot["start_time"], self.language
        )

    def process(self, text):

        if not isinstance(text, str):
            return None

        value = normalize(text)

        if self.stage is None:

            action = detect_action(text)

            if action is None:
                return None

            self.reset()
            self.action = action
            self.language = (
                "fr" if _detect_action_french(text)
                else "en"
            )

            return self.ask(
                "name",
                "Bien sur. Quel est votre nom et votre prenom ?"
            )

        if self.stage == "name":

            name = re.sub(
                r"^(?:je m'appelle|mon nom est|je suis|"
                r"my name is|i am|i'm)\s+",
                "", text.strip(),
                flags=re.IGNORECASE
            ).strip(" .,!")

            parts = name.split()

            valid = (
                2 <= len(parts) <= 6
                and len(name) <= 100
                and all(
                    all(c.isalpha() or c in "-'\u2019" for c in p)
                    and any(c.isalpha() for c in p)
                    for p in parts
                )
            )

            if not valid:
                return self.fail(
                    "Pouvez-vous preciser votre nom et votre prenom ?"
                )

            self.name = name

            return self.ask("age", "Merci. Quel age avez-vous ?")

        if self.stage == "age":

            match = re.fullmatch(
                r"(?:(?:j'ai|i am|i'm)\s+)?"
                r"(\d{1,3})(?:\s+(?:ans|years old|years))?",
                value.strip(".!")
            )

            if not match or not 0 <= int(match.group(1)) <= 120:
                return self.fail("Pouvez-vous preciser votre age ?")

            self.age = int(match.group(1))

            return self.ask(
                "exam",
                "Pour quel examen avez-vous pris rendez-vous ?"
            )

        if self.stage == "exam":

            exam_text = text

            if self.language == "en":
                from src.multilingual.english_exam_adapter import (
                    EnglishExamAdapter
                )

                if getattr(self, "_english_exam_adapter", None) is None:
                    self._english_exam_adapter = EnglishExamAdapter()

                try:
                    exam_text = self._english_exam_adapter.translate(text)
                except Exception:
                    return self.fail(
                        "Pouvez-vous preciser le type d'examen et la partie du corps ?"
                    )

                if not isinstance(exam_text, str) or not exam_text.strip():
                    return self.fail(
                        "Pouvez-vous preciser le type d'examen et la partie du corps ?"
                    )

            result = decide_match(exam_text)

            if result["status"] != "matched":
                return self.fail(
                    "Pouvez-vous preciser le type d'examen et la partie du corps ?"
                )

            exam = result["exam"]
            self.exam_id = exam["exam_id"]
            self.exam_name = exam.get("exam_name", text)

            return self.ask(
                "date",
                "Quelle est la date de votre rendez-vous actuel ?"
            )

        if self.stage == "date":

            date_text = normalize_admin_date(
                text, self.reference or datetime.now()
            )

            constraints = extract_temporal_constraints(
                date_text,
                reference=self.reference or datetime.now()
            )

            day = constraints.get("date_from")
            end = constraints.get("date_to")

            if (
                constraints.get("status") != "parsed"
                or not day or day != end
            ):
                return self.fail(
                    "Indiquez une date precise, par exemple le 4 decembre, "
                    "ou au format annee-mois-jour."
                )

            result = identify_appointment(
                self.db_path,
                self.name,
                self.age,
                day,
                self.exam_id
            )

            if result["status"] == "appointment_not_found":
                self.lookup_attempts += 1

                if self.lookup_attempts < 2:
                    self.name = None
                    self.age = None
                    self.exam_id = None
                    self.exam_name = None

                    message = (
                        "Je n'ai pas retrouve votre rendez-vous. "
                        "Verifions ensemble vos informations. "
                        "Quel est votre nom et votre prenom ?"
                    )

                    if self.language == "en":
                        message = (
                            "I could not find your appointment. "
                            "Let us check your information again. "
                            "What is your first and last name?"
                        )

                    return self.ask("name", message)

            # Remove identity data after lookup.
            self.name = None
            self.age = None

            if result["status"] != "appointment_identified":

                self.reset()

                return self.response(
                    "admin_handoff",
                    "Je ne peux pas identifier votre rendez-vous "
                    "avec certitude. Le secretariat pourra vous aider.",
                    reason="appointment_identification_failed"
                )

            self.appointment = result["appointment"]

            if self.action == "cancel":

                return self.ask(
                    "confirmation",
                    "Confirmez-vous l'annulation de votre rendez-vous "
                    + self.exam_name + " du "
                    + self.format_slot(self.appointment) + " ?"
                )

            return self.ask(
                "new_date",
                "Pour quelle nouvelle date souhaitez-vous "
                "deplacer votre rendez-vous ?"
            )

        if self.stage == "new_date":

            date_text = normalize_admin_date(
                text, self.reference or datetime.now()
            )

            result = search_dynamic_availability(
                self.exam_id,
                date_text,
                reference=self.reference,
                db_path=self.db_path,
                limit=4
            )

            if result["status"] == "availability_unavailable":
                self.reset()
                return self.response(
                    "admin_handoff",
                    "L'agenda est indisponible. Votre rendez-vous "
                    "actuel est conserve.",
                    reason="agenda_unavailable"
                )

            if result["status"] == "needs_clarification":
                return self.fail(
                    "Pouvez-vous preciser la date souhaitee ?"
                )

            self.slots = [
                slot for slot in result["slots"]
                if slot["slot_id"] != self.appointment["slot_id"]
            ][:3]

            if not self.slots:
                return self.fail(
                    "Aucun nouveau creneau disponible pour cette "
                    "periode. Quelle autre date vous conviendrait ?"
                )

            options = [
                f"Option {i+1} : {self.format_slot(slot)}."
                for i, slot in enumerate(self.slots)
            ]

            return self.ask(
                "slot",
                "Voici les disponibilites. "
                + " ".join(options)
                + " Quelle option preferez-vous ?"
            )

        if self.stage == "slot":

            self.selected = select_multilingual_slot(
                text, self.slots
            )

            if self.selected is None:
                return self.fail(
                    "Veuillez choisir une des options proposees."
                )

            return self.ask(
                "confirmation",
                "Votre rendez-vous du "
                + self.format_slot(self.appointment)
                + " sera deplace au "
                + self.format_slot(self.selected)
                + ". Confirmez-vous cette modification ?"
            )

        if self.stage == "confirmation":

            decision = interpret_confirmation(text)["decision"]

            if decision == "rejected":

                self.reset()

                return self.response(
                    "admin_operation_abandoned",
                    "D'accord. Votre rendez-vous reste inchange."
                )

            if decision != "confirmed":
                return self.fail(
                    "Confirmez-vous cette operation ? "
                    "Repondez par oui ou non."
                )

            action = self.action

            result = manage_appointment(
                self.db_path,
                self.appointment["patient_reference"],
                action,
                confirmed=True,
                new_slot_id=(
                    self.selected["slot_id"]
                    if self.selected else None
                ),
                expected_appointment_id=self.appointment["appointment_id"],
                expected_old_slot_id=self.appointment["slot_id"]
            )

            self.reset()

            if result["status"] == "appointment_cancelled":
                return self.response(
                    "appointment_cancelled",
                    "Votre rendez-vous a bien ete annule.",
                    administrative_completed=True
                )

            if result["status"] == "appointment_rescheduled":
                return self.response(
                    "appointment_rescheduled",
                    "Votre rendez-vous a bien ete modifie.",
                    administrative_completed=True
                )

            return self.response(
                "admin_handoff",
                "La modification n'a pas pu etre effectuee. "
                "Aucune modification supplementaire n'a ete appliquee.",
                reason="administrative_transaction_failed"
            )

        return None
