import re
import unicodedata


CONFIRMATIONS = {
    "yes",
    "yes i confirm",
    "i confirm",
    "that's correct",
    "that is correct",
    "correct",
    "oui",
    "oui je confirme",
    "je confirme",
    "c'est correct",
    "c'est bien ca",
    "ey",
    "ey s7i7",
    "s7i7",
    "na3am",
}

REJECTIONS = {
    "no",
    "no that's wrong",
    "no that is wrong",
    "that's wrong",
    "not correct",
    "non",
    "non ce n'est pas ca",
    "ce n'est pas ca",
    "c'est faux",
    "le",
    "le moch hedha",
    "moch hedha",
}


def normalize(text):
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(
        character
        for character in text
        if not unicodedata.combining(character)
    )
    text = text.replace("’", "'")
    text = re.sub(r"[^\w\s']", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def interpret_confirmation(text):
    if not isinstance(text, str) or "?" in text:
        return {
            "decision": "unclear",
            "confidence_type": "none"
        }

    normalized = normalize(text)

    words = normalized.split()

    if (
        len(words) > 1
        and len(set(words)) == 1
        and words[0] in {"oui", "non", "yes", "no", "ey", "le"}
    ):
        normalized = words[0]

    if normalized in CONFIRMATIONS:
        return {
            "decision": "confirmed",
            "confidence_type": "explicit_rule",
        }

    if normalized in REJECTIONS:
        return {
            "decision": "rejected",
            "confidence_type": "explicit_rule",
        }

    return {
        "decision": "unclear",
        "confidence_type": "none",
    }
