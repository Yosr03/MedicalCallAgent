
import re
import unicodedata


def normalize(text):
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
    )
    text = re.sub(r"[?!.,]", "", text)
    return " ".join(text.split())


PATTERNS = {
    "FAQ003": [
        r"how (?:can|do) i (?:book|make|schedule) an appointment",
        r"comment (?:prendre|reserver) un rendez-vous",
        r"kifech nekhou rendez-vous"
    ],
    "FAQ004": [
        r"how (?:can|do) i cancel (?:an|my) appointment",
        r"comment annuler (?:un|mon) rendez-vous",
        r"kifech nannuli rendez-vous"
    ],
    "FAQ007": [
        r"can i choose my appointment date",
        r"can i choose my appointment time",
        r"puis-je choisir la date de mon rendez-vous",
        r"est-ce que je peux choisir mon creneau",
        r"najjem nekhtar date mta3 rendez-vous"
    ],
    "FAQ009": [
        r"how (?:can|do) i (?:reschedule|modify|change) (?:an|my) appointment",
        r"comment modifier (?:un|mon) rendez-vous",
        r"kifech nbaddel rendez-vous"
    ]
}


def detect_administrative_faq(text):
    normalized = normalize(text)

    for faq_id, patterns in PATTERNS.items():
        if any(
            re.fullmatch(pattern, normalized)
            for pattern in patterns
        ):
            return faq_id

    return None
