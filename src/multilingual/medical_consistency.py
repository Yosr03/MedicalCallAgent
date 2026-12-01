import re
import unicodedata


CONCEPTS = {
    "thorax": {
        "en": [
            r"\bchest\b",
            r"\bthoracic\b",
        ],
        "fr": [
            r"\bthorax\b",
            r"\bthorac\w*\b",
            r"\bpoitrine\b",
        ],
    },
    "brain": {
        "en": [
            r"\bbrain\b",
            r"\bcerebral\b",
        ],
        "fr": [
            r"\bcerveau\b",
            r"\bcerebral\w*\b",
        ],
    },
    "abdomen": {
        "en": [
            r"\babdomen\b",
            r"\babdominal\b",
        ],
        "fr": [
            r"\babdomen\b",
            r"\babdominal\w*\b",
            r"\bventre\b",
        ],
    },
    "knee": {
        "en": [r"\bknee\b"],
        "fr": [r"\bgenou\b"],
    },
    "right": {
        "en": [r"\bright\b"],
        "fr": [r"\bdroit\w*\b"],
    },
    "left": {
        "en": [r"\bleft\b"],
        "fr": [r"\bgauch\w*\b"],
    },
}


def normalize(text):
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(
        character
        for character in text
        if not unicodedata.combining(character)
    )


def extract_concepts(text, language):
    normalized = normalize(text)
    found = set()

    for concept, patterns in CONCEPTS.items():
        if any(
            re.search(pattern, normalized)
            for pattern in patterns[language]
        ):
            found.add(concept)

    return found


def check_medical_consistency(original, translated):
    original_concepts = extract_concepts(original, "en")
    translated_concepts = extract_concepts(translated, "fr")

    missing = sorted(original_concepts - translated_concepts)

    laterality_conflict = (
        ("right" in original_concepts and "left" in translated_concepts)
        or
        ("left" in original_concepts and "right" in translated_concepts)
    )

    return {
        "original_concepts": sorted(original_concepts),
        "translated_concepts": sorted(translated_concepts),
        "missing_concepts": missing,
        "laterality_conflict": laterality_conflict,
        "consistent": not missing and not laterality_conflict,
        "requires_clarification": bool(missing or laterality_conflict),
    }
