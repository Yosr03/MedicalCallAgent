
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
