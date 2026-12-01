
import re
import unicodedata


CHOICES = {
    "1": 0,
    "premier": 0,
    "premiere": 0,
    "le premier": 0,
    "la premiere": 0,

    "2": 1,
    "deuxieme": 1,
    "le deuxieme": 1,
    "second": 1,

    "3": 2,
    "troisieme": 2,
    "le troisieme": 2,
}


def normalize_text(text):
    text = text.lower().strip()

    text = unicodedata.normalize("NFD", text)
    text = "".join(
        char for char in text
        if unicodedata.category(char) != "Mn"
    )

    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


def select_slot(patient_text, available_slots):
    """
    Sélectionne un créneau dans une liste déjà proposée.
    Ne réserve aucun rendez-vous.
    """

    if not available_slots:
        return None

    normalized = normalize_text(patient_text)

    if normalized in CHOICES:
        index = CHOICES[normalized]
    else:
        matches = []

        for choice, index in CHOICES.items():
            if re.search(
                rf"\b{re.escape(choice)}\b",
                normalized,
            ):
                matches.append(index)

        # Refuser les demandes ambiguës
        if len(set(matches)) != 1:
            return None

        index = matches[0]

    if index >= len(available_slots):
        return None

    return available_slots[index]


# Strict multilingual selection of a proposed slot.
def select_multilingual_slot(text, available_slots):
    import unicodedata
    import re

    if not isinstance(text, str):
        return None

    normalized = "".join(
        c for c in unicodedata.normalize("NFKD", text.casefold())
        if not unicodedata.combining(c)
    )
    normalized = re.sub(r"[.!?]+$", "", normalized.strip())
    normalized = " ".join(normalized.split())

    choices = {
        0: {
            "1", "option 1", "first", "the first",
            "the first one", "first slot",
            "premier", "le premier", "la premiere",
            "premiere", "premier creneau",
            "awel", "el awel", "loul", "el loul",
            "nheb el awel",
        },
        1: {
            "2", "option 2", "second", "the second",
            "the second one", "second slot",
            "deuxieme", "le deuxieme", "la deuxieme",
            "deuxieme creneau",
            "theni", "el theni", "etheni",
            "nheb el theni",
        },
        2: {
            "3", "option 3", "third", "the third",
            "the third one", "third slot",
            "troisieme", "le troisieme", "la troisieme",
            "troisieme creneau",
            "theleth", "el theleth", "ethelet",
            "nheb el theleth",
        },
    }

    for index, aliases in choices.items():
        if normalized in aliases:
            if index < len(available_slots):
                return available_slots[index].copy()

    return None
