import re
import unicodedata

from src.rag.faq_retriever import FAQRetriever
from src.safety.multilingual_emergency import (
    detect_multilingual_emergency
)


def normalize(text):
    text = unicodedata.normalize("NFKD", text.casefold())

    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
    )

    text = text.replace("\u2019", "'")
    text = re.sub(r"[^\w\s']", " ", text)

    return re.sub(r"\s+", " ", text).strip()


# Controlled retrieval queries.
# Answers remain exclusively in the original FAQ.

FAQ_QUERIES = {
    "FAQ001": [
        "What are your opening hours?",
        "What are your schedules?",
        "What is your schedule?",
        "What time do you open?",
        "What time do you close?",
        "When are you open?",
        "Are you open on Saturday?",
        "Quels sont vos horaires ?",
        "A quelle heure ouvrez-vous ?",
        "A quelle heure fermez-vous ?",
    ],

    "FAQ002": [
        "Where is your clinic located?",
        "Where is the imaging center located?",
        "Where is the center located?",
        "Where is the center?",
        "What is your address?",
        "Directions to your clinic",
        "Where is your clinic?",
        "Quelle est votre adresse ?",
        "Ou se trouve votre centre ?",
    ],

    "FAQ003": [
        "How can I book an appointment?",
        "How do I make an appointment?",
        "How can I schedule an appointment?",
        "How do I book an appointment?",
        "Comment prendre rendez-vous ?",
    ],

    "FAQ004": [
        "How can I cancel an appointment?",
        "How do I cancel my appointment?",
        "What is your cancellation policy?",
        "Comment annuler mon rendez-vous ?",
    ],

    "FAQ005": [
        "What documents should I bring?",
        "What documents do I need?",
        "Which documents should I bring?",
        "What documents are required?",
        "Quels documents dois-je apporter ?",
        "Quels papiers faut-il apporter ?",
    ],

    "FAQ006": [
        "What examinations do you offer?",
        "What exams do you offer?",
        "Which exams do you offer?",
        "Which examinations do you offer?",
        "What types of exams do you offer?",
        "What kind of exams do you offer?",
        "What kinds of examinations do you offer?",
        "Which imaging services do you provide?",
        "What imaging services do you offer?",
        "What scans do you offer?",
        "What examinations are available at your centre?",
        "What examinations are available at your center?",
        "What types of examinations do you offer?",
        "What imaging examinations are offered?",
        "Quels types d'examens proposez-vous ?",
    ],

    "FAQ007": [
        "Can I choose my appointment date?",
        "Can I choose the date of my appointment?",
        "Can I choose my appointment time?",
        "Puis-je choisir la date de mon rendez-vous ?",
    ],

    "FAQ008": [
        "Are you open on Sunday?",
        "Is the center open on Sunday?",
        "Do you open on Sundays?",
        "Etes-vous ouverts le dimanche ?",
    ],

    "FAQ009": [
        "How can I reschedule my appointment?",
        "How do I change an existing appointment?",
        "Can I modify an existing appointment?",
        "Comment modifier mon rendez-vous ?",
    ],

    "FAQ010": [
        "How can I get information about exam preparation?",
        "Where can I get preparation instructions?",
        "Who can explain the preparation instructions?",
        "Comment obtenir les consignes de preparation ?",
    ],
}


MEDICAL_PATTERN = re.compile(
    r"\b(?:pacemaker|pregnan\w*|enceinte|grossesse|"
    r"allerg\w*|injection\w*|inject\w*|contrast|"
    r"contraste|contraindication\w*|"
    r"contre indication\w*|danger\w*|"
    r"risque\w*|risk\w*|fasting|"
    r"jeuner|jeun|medication\w*|"
    r"medicament\w*|symptom\w*|"
    r"stimulateur cardiaque)\b"
)

UNSUPPORTED_PATTERN = re.compile(
    r"\b(?:price\w*|cost\w*|fee\w*|"
    r"insurance|reimbursement|coverage|"
    r"prix|tarif\w*|cout\w*|"
    r"rembours\w*|assurance|"
    r"prise en charge)\b"
)

AVAILABILITY_PATTERN = re.compile(
    r"\b(?:available|availability|"
    r"free slot\w*|next slot\w*|"
    r"disponible\w*|disponibilite\w*|"
    r"creneau\w*|tomorrow|"
    r"demain|next week|semaine prochaine)\b"
)


class MultilingualFAQRetriever:

    def __init__(self):

        self.retriever = FAQRetriever()

        self.documents = {
            doc["id"]: doc
            for doc in self.retriever.documents
        }

        self.index = {}

        for faq_id, queries in FAQ_QUERIES.items():

            if faq_id not in self.documents:
                raise ValueError(
                    f"Missing FAQ document: {faq_id}"
                )

            all_queries = [
                self.documents[faq_id]["question"],
                *queries,
            ]

            for query in all_queries:

                key = normalize(query)

                if (
                    key in self.index
                    and self.index[key] != faq_id
                ):
                    raise ValueError(
                        f"Ambiguous FAQ alias: {query}"
                    )

                self.index[key] = faq_id

    def result(self, status, reason, **extra):

        return {
            "status": status,
            "reason": reason,
            "source": None,
            "answer": None,
            "booking_authorized": False,
            "automatic_action_allowed": False,
            **extra,
        }

    def retrieve(self, question):

        if not isinstance(question, str):
            return self.result(
                "needs_clarification",
                "invalid_question"
            )

        text = normalize(question)

        if not text:
            return self.result(
                "needs_clarification",
                "empty_question"
            )

        if detect_multilingual_emergency(
            question
        ).get("emergency_detected"):

            return self.result(
                "emergency_handoff",
                "emergency_detected"
            )

        if MEDICAL_PATTERN.search(text):

            return self.result(
                "human_transfer",
                "medical_question"
            )

        if UNSUPPORTED_PATTERN.search(text):

            return self.result(
                "human_transfer",
                "unsupported_information"
            )

        if AVAILABILITY_PATTERN.search(text):

            return self.result(
                "availability_required",
                "dynamic_information_required"
            )

        faq_id = self.index.get(text)

        if faq_id is not None:

            document = self.documents[faq_id]

            return self.result(
                "answered",
                "controlled_query_match",
                source=faq_id,
                answer=document["answer"],
                category=document["category"],
                answer_language="fr",
                retrieval_method="controlled_alias",
            )

        # TF-IDF candidates for evaluation only.
        # No unvalidated similarity-based answer.

        candidates = self.retriever.search(
            question,
            top_k=2
        )

        return self.result(
            "human_transfer",
            "unrecognized_question",
            candidates=[
                {
                    "source": doc["id"],
                    "score": doc["score"],
                }
                for doc in candidates
            ],
        )
