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


def _interpret_safety_answer_existing(text, question_id=None):
    import re

    if not isinstance(text, str):
        return "unclear"

    def normalize(value):
        value = unicodedata.normalize("NFKD", value.casefold())
        value = "".join(
            c for c in value if not unicodedata.combining(c)
        )
        value = value.replace(chr(8217), "'")
        value = re.sub(r"[^a-z0-9 ]", " ", value)
        return " ".join(value.split())

    if "?" in text:
        return "unclear"

    normalized = normalize(text)

    words = normalized.split()

    if (
        len(words) > 1
        and len(set(words)) == 1
        and words[0] in {"oui", "non", "yes", "no", "ey", "le"}
    ):
        normalized = words[0]

    positive = POSITIVE | {
        "oui je porte un stimulateur cardiaque",
        "oui je porte un pacemaker",
        "oui j ai un stimulateur cardiaque",
        "oui j ai un pacemaker",
        "oui j en porte un",
        "je porte un stimulateur cardiaque",
        "je porte un pacemaker",
        "j ai un pacemaker",
        "yes i have a pacemaker",
        "ey 3andi pacemaker",
    }

    negative = NEGATIVE | {
        "non je ne porte pas de stimulateur cardiaque",
        "je ne porte pas de stimulateur cardiaque",
        "non je ne porte pas de pacemaker",
        "je ne porte pas de pacemaker",
        "non je n ai pas de stimulateur cardiaque",
        "non je n ai pas de pacemaker",
        "je n ai pas de pacemaker",
        "non je n en porte pas",
        "non je n en ai pas",
        "non j en ai pas",
        "non pas du tout",
        "non aucun",
        "no i do not have a pacemaker",
        "no i don t have a pacemaker",
        "le ma3andich pacemaker",
    }


    if question_id in {"SAF002", "SAF003", "SAF004"}:
        negative = negative | {

        "non je n ai pas de consignes particulieres",
        "non je n ai aucune consigne particuliere",
        "non aucune consigne particuliere",
        "je n ai pas de consignes particulieres",
        "je n ai aucune consigne particuliere",
        "non je n ai pas de consigne medicale particuliere",
        "non je n ai recu aucune consigne particuliere",
        "non je n ai pas recu de consignes particulieres",
        "non aucune consigne",
        "non rien de particulier",
        "no i have no special instructions",
        "no i have not received any special instructions",
        "no special instructions",
        "le ma3andich ta3limet khassa",

        }

    if normalized in {normalize(v) for v in positive}:
        return "positive"

    if normalized in {normalize(v) for v in negative}:
        return "negative"

    return "unclear"


def interpret_safety_answer(text, question_id=None):
    import re
    import unicodedata

    original = _interpret_safety_answer_existing(
        text, question_id=question_id
    )

    if original != "unclear":
        return original

    if not isinstance(text, str):
        return original

    normalized = unicodedata.normalize("NFKD", text)

    normalized = "".join(
        c for c in normalized
        if not unicodedata.combining(c)
    ).casefold()

    normalized = normalized.replace("\u2019", "'")

    normalized = re.sub(
        r"[,.!]", " ", normalized
    )

    normalized = " ".join(normalized.split())

    negative_answers = {
        "no i don't",
        "no i do not",
        "no i don't have",
        "no i do not have",
        "no i don't have any",
        "no i do not have any",
        "no i haven't",
        "no i have not",
        "non je n'en ai pas",
        "non je n ai pas",
        "non je n'ai pas",
        "non pas du tout",
    }

    # Only exact, context-dependent negative answers.
    # Never accept additional symptoms or conditions.
    if normalized in negative_answers:
        return "negative"

    return original



# Fixed questionnaires for the simulated academic project.
# These are not clinically validated protocols.

def make_question(identifier, fr, en, arabizi):
    return {
        "id": identifier,
        "fr": fr,
        "en": en,
        "arabizi": arabizi,
    }


MODALITY_QUESTIONS = {
    "irm": QUESTIONS,
    "scanner": [
        make_question(
            "SAF002",
            "Avez-vous une consigne m\u00e9dicale particuli\u00e8re concernant votre scanner ?",
            "Have you received any special medical instructions for your CT scan?",
            "3andek ta3limet tebbiya khassa bel scanner ?",
        )
    ],
    "radio": [
        make_question(
            "SAF003",
            "Avez-vous une consigne m\u00e9dicale particuli\u00e8re concernant votre radiographie ?",
            "Have you received any special medical instructions for your X-ray?",
            "3andek ta3limet tebbiya khassa bel radio ?",
        )
    ],
    "echographie": [
        make_question(
            "SAF004",
            "Avez-vous une consigne m\u00e9dicale particuli\u00e8re concernant votre \u00e9chographie ?",
            "Have you received any special medical instructions for your ultrasound?",
            "3andek ta3limet tebbiya khassa bel echographie ?",
        )
    ],
    "mammographie": [
        make_question(
            "SAF005",
            "Portez-vous des implants mammaires ?",
            "Do you have breast implants?",
            "3andek implants mammaires ?",
        )
    ],
}

CONTRAST_QUESTION = make_question(
    "SAF006",
    "Avez-vous d\u00e9j\u00e0 eu une r\u00e9action \u00e0 un produit de contraste ?",
    "Have you ever had a reaction to a contrast agent?",
    "Saretlek reaction men produit de contraste 9bal ?",
)


def normalize_profile(value):
    return "".join(
        c for c in unicodedata.normalize("NFKD", str(value).casefold())
        if not unicodedata.combining(c)
    ).strip()


def select_safety_questions(exam):
    import csv
    from pathlib import Path

    if not isinstance(exam, dict):
        return []

    exam_id = exam.get("exam_id")

    if exam_id:
        catalogue = Path("data/exams/catalogue_examens.csv")

        try:
            with catalogue.open(encoding="utf-8-sig") as f:
                matches = [
                    row for row in csv.DictReader(f)
                    if row.get("exam_id") == exam_id
                ]
        except (OSError, ValueError):
            return []

        if len(matches) != 1:
            return []

        exam = matches[0]

    modality = normalize_profile(exam.get("modality", ""))
    name = normalize_profile(exam.get("exam_name", ""))

    questions = [
        q.copy() for q in MODALITY_QUESTIONS.get(modality, [])
    ]

    if questions and modality in {"scanner", "irm"}:
        if "avec injection" in name:
            questions.append(CONTRAST_QUESTION.copy())

    return questions


class PreExamSafety:
    def __init__(self, language="fr", exam=None):
        self.language = (
            language if language in {"fr", "en", "arabizi"}
            else "fr"
        )
        self.questions = (
            [q.copy() for q in QUESTIONS]
            if exam is None
            else select_safety_questions(exam)
        )
        self.index = 0
        self.status = "not_started"
        self.clarifications = 0

    def result(self, reason=None):
        question = None

        if self.status == "waiting_safety_answer":
            question = self.questions[self.index][self.language]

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
            if not self.questions:
                self.status = "human_transfer_required"
                return self.result("missing_safety_protocol")

            self.status = "waiting_safety_answer"

        return self.result()

    def process(self, text):
        if self.status != "waiting_safety_answer":
            return self.result()

        decision = interpret_safety_answer(text, question_id=self.questions[self.index]["id"])

        current = self.questions[self.index]["id"]

        if current != "SAF001" and decision == "negative":
            normalized = normalize_profile(text)
            normalized = normalized.replace(chr(8217), "'")

            if "pacemaker" in normalized or "stimulateur" in normalized:
                decision = "unclear"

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

        if self.index >= len(self.questions):
            self.status = "safety_script_completed"

        return self.result()
