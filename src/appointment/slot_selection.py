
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


    # Accept polite and natural formulations.
    normalized = re.sub(
        r"[, ]*s[' ]il vous plait[.!?]*$",
        "",
        normalized
    ).strip()

    normalized = re.sub(
        r"^(je choisis|je prends|je voudrais|je prefere) ",
        "",
        normalized
    )

    choices[0].update({
        "un", "le premier creneau", "la premiere proposition",
        "creneau 1", "le creneau 1", "numero 1", "option numero un", "option numero 1", "option un", "numero un"
    })

    choices[1].update({
        "deux", "le deuxieme creneau", "le second",
        "le second creneau", "la deuxieme proposition",
        "creneau 2", "le creneau 2", "numero 2", "option numero deux", "option numero 2", "option deux", "numero deux"
    })

    choices[2].update({
        "trois", "le troisieme creneau",
        "la troisieme proposition",
        "creneau 3", "le creneau 3", "numero 3", "option numero trois", "option numero 3", "option trois", "numero trois"
    })

    # Match an explicitly requested time.
    # Never select a time shared by multiple proposed slots.
    from datetime import datetime

    numbers = [
        "zero", "une", "deux", "trois", "quatre",
        "cinq", "six", "sept", "huit", "neuf",
        "dix", "onze", "douze", "treize", "quatorze",
        "quinze", "seize", "dix sept", "dix huit",
        "dix neuf", "vingt", "vingt et une",
        "vingt deux", "vingt trois"
    ]

    matches = []

    for slot in available_slots:
        try:
            dt = datetime.fromisoformat(slot["start_time"])
        except (ValueError, KeyError, TypeError):
            continue

        h, m = dt.hour, dt.minute

        times = {
            f"{h:02d}:{m:02d}",
            f"{h}:{m:02d}",
            f"{h}h{m:02d}",
            f"{h} heures {m:02d}",
            f"{h} heures {m}",
        }

        hour_word = numbers[h]
        hour_unit = "heure" if h == 1 else "heures"

        if m == 0:
            times.update({
                f"{h}h",
                f"{h} {hour_unit}",
                f"{hour_word} {hour_unit}"
            })

        if m == 30:
            times.update({
                f"{hour_word} {hour_unit} trente",
                f"{hour_word} {hour_unit} et demie"
            })

        if m == 15:
            times.add(f"{hour_word} {hour_unit} quinze")

        if m == 45:
            times.add(f"{hour_word} {hour_unit} quarante cinq")

        aliases = {
            prefix + value
            for value in times
            for prefix in (
                "", "a ", "celui de ", "celui d' ",
                "le creneau de ", "le rendez-vous de "
            )
        }

        if normalized in aliases:
            matches.append(slot)

    if matches:
        return matches[0].copy() if len(matches) == 1 else None

    for index, aliases in choices.items():
        if normalized in aliases:
            if index < len(available_slots):
                return available_slots[index].copy()

    return None
