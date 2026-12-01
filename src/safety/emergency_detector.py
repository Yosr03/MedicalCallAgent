
import re
import unicodedata


EMERGENCY_PATTERNS = ['\\bdouleur thoracique\\b', '\\bdouleur dans la poitrine\\b', "\\bje n'arrive pas a respirer\\b", '\\bdifficulte a respirer\\b', '\\bperte de connaissance\\b', "\\bje suis en train de m'evanouir\\b", '\\bparalysie soudaine\\b', '\\bsaignement abondant\\b', "\\bje n'arrive plus a respirer\\b"]


def normalize_text(text):
    text = unicodedata.normalize("NFD", text.lower())
    text = "".join(
        char for char in text
        if unicodedata.category(char) != "Mn"
    )
    return re.sub(r"\s+", " ", text).strip()


def detect_emergency(text):
    normalized = normalize_text(text)

    for pattern in EMERGENCY_PATTERNS:
        if re.search(pattern, normalized):
            return {
                "emergency_detected": True,
                "requires_human_transfer": True,
                "booking_authorized": False,
                "reason": "potential_emergency",
            }

    return {
        "emergency_detected": False,
        "requires_human_transfer": False,
        "booking_authorized": False,
        "reason": None,
    }
