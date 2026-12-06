import re

from src.safety.emergency_detector import detect_emergency


ENGLISH_EMERGENCY_PATTERNS = [
    r"\b(?:blood\s+(?:will\s+not|won.t|does\s+not|doesn.t)\s+stop)\b",
    r"\b(?:a\s+lot\s+of\s+blood)\b",
    r"\b(?:collapsed|collapse)\b",
    r"\bunresponsive\b",
    r"\b(?:cannot|can't|cant|unable to)\s+breathe\b",
    r"\b(?:difficulty|trouble)\s+breathing\b",
    r"\b(?:severe|intense|crushing)\s+chest\s+pain\b",
    r"\b(?:heavy|severe|uncontrolled)\s+bleeding\b",
    r"\bbleed(?:ing)?\s+(?:heavily|severely|uncontrollably)\b",
    r"\b(?:lost consciousness|unconscious|passed out)\b",
    r"\b(?:signs of a stroke|having a stroke)\b",
]


def detect_multilingual_emergency(text):
    if not isinstance(text, str) or not text.strip():
        return {
            "emergency_detected": False,
            "source": "empty_input"
        }

    original = detect_emergency(text)

    if original["emergency_detected"]:
        return {
            "emergency_detected": True,
            "source": "existing_detector"
        }

    normalized = text.casefold()

    for pattern in ENGLISH_EMERGENCY_PATTERNS:
        if re.search(pattern, normalized):
            return {
                "emergency_detected": True,
                "source": "english_emergency_patterns"
            }

    return {
        "emergency_detected": False,
        "source": "no_known_pattern"
    }




# CENTRAL_EMERGENCY_EXTENSION

import unicodedata

from src.multilingual.arabizi_safety import (
    check_arabizi_safety
)


ADDITIONAL_EMERGENCY_PATTERNS = {

    "english": [

        # Respiratory distress
        r"\b(?:struggling|struggle|struggles)\s+to\s+breathe\b",

        r"\b(?:can\s+barely|can\s+hardly|cannot\s+properly)\s+breathe\b",

        r"\b(?:gasping\s+for\s+air|unable\s+to\s+catch\s+(?:my|his|her|their)\s+breath)\b",

        r"\b(?:not\s+breathing|stopped\s+breathing)\b",

        r"\b(?:shortness\s+of\s+breath|severe\s+breathlessness)\b",

        # Sudden motor impairment
        r"\bsuddenly\s+(?:cannot|can't|cant|could\s+not|is\s+unable\s+to)\s+move\b",

        r"\b(?:sudden|suddenly)\s+(?:weakness|paralysis)\b",

        # Consciousness and bleeding
        r"\b(?:not\s+waking\s+up|not\s+responding)\b",

        r"\bbleeding\b.{0,40}\b(?:will\s+not|won't|does\s+not|doesn't)\s+stop\b",

    ],

    "french": [

        # Respiration
        r"\b(?:ne\s+)?(?:peux|peut|pouvons|peuvent)\s+(?:plus|pas)\s+respirer\b",

        r"\b(?:n'arrive|n'arrivent|arrive)\s+(?:plus|pas)\s+a\s+respirer\b",

        r"\b(?:du|de|beaucoup\s+de|tres\s+mal|enormement\s+de)\s+mal\s+a\s+respirer\b",

        r"\b(?:du\s+mal|des\s+difficultes|une\s+difficulte)\s+a\s+respirer\b",

        r"\b(?:detresse\s+respiratoire|etouffe|etouffement)\b",

        r"\b(?:ne\s+respire\s+plus|ne\s+respire\s+pas)\b",

        # Conscience
        r"\b(?:perdu|perd|perte\s+de)\s+connaissance\b",

        r"\b(?:inconscient|inconsciente|inconscients|inconscientes)\b",

        # Saignement
        r"\bsaignement\b.{0,40}\b(?:ne\s+s'arrete\s+pas|continue|abondant|important)\b",

        r"\b(?:saigne|saignent)\s+(?:beaucoup|abondamment)\b",

        # Douleur thoracique
        r"\b(?:forte|violente|intense)\s+douleur\s+(?:thoracique|dans\s+la\s+poitrine)\b",

        # Deficit moteur soudain
        r"\b(?:soudainement|brutalement)\b.{0,45}\b(?:bouger|paralyse|paralysee)\b",

        r"\b(?:ne\s+)?(?:peux|peut)\s+plus\s+bouger\b",

    ],

    "arabizi": [

        # Respiration : premiere et troisieme personne
        r"\b(?:ma3adech|maadech|ma3adch|maadch)\s+(?:najem|najm|ynajem|ynajm|tnajem|tnajm)\s+(?:netnaffes|yetnaffes|tetnaffes|netnafess|yetnafess|tetnafess)\b",

        r"\b(?:ma3adech|maadech)\s+(?:netnaffes|yetnaffes|tetnaffes)\b",

        # Douleur thoracique
        r"\b(?:wji3a|wja3|wji3a)\s+(?:9wiya|9wi|kbira|kbir)\s+fi\s+(?:sadri|sadrou|sadrha|sadr)\b",

        # Perte de connaissance
        r"\b(?:f9adt|f9ad|f9adet|f9det|fa9ad|fa9det)\s+(?:el\s+)?wa3y\b",

        # Hemorragie
        r"\b(?:nzif|nzef|nanzef|yanzef|tanzef)\s+(?:barcha|barsha)\b",

        # Perte de mobilite
        r"\b(?:ma3adech|maadech|ma3adch)\s+(?:najem|ynajem|tnajem)\s+(?:n7arrek|y7arrek|t7arrek|n7arek|y7arek|t7arek)\b",

    ],
}


def normalize_emergency_text(text):

    text = unicodedata.normalize(
        "NFKD", text.casefold()
    )

    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )

    text = text.replace("’", "'")
    text = text.replace("‘", "'")

    return re.sub(r"\s+", " ", text).strip()


# Conservation du detecteur original.
_legacy_multilingual_emergency = (
    detect_multilingual_emergency
)


def detect_multilingual_emergency(text):

    if not isinstance(text, str) or not text.strip():
        return {
            "emergency_detected": False,
            "source": "empty_input",
        }

    normalized = normalize_emergency_text(text)

    explicit_emergency = re.sub(
        r"[^a-z0-9\s]", " ", normalized
    )

    explicit_emergency = re.sub(
        r"\s+", " ", explicit_emergency
    ).strip()

    emergency_patterns = [
        r"^(?:urgence|une urgence|urgent)$",
        r"\bj ai une urgence\b",
        r"\bc est (?:une urgence|urgent)\b",
        r"\bil y a une urgence\b",
        r"^(?:emergency|an emergency)$",
        r"\b(?:i have|we have) an emergency\b",
        r"\b(?:this is|it is|it s) an emergency\b",
        r"\bfama urgence\b",
        r"\b3andi urgence\b"
    ]

    if any(
        re.search(pattern, explicit_emergency)
        for pattern in emergency_patterns
    ):
        return {
            "emergency_detected": True,
            "source": "explicit_emergency_declaration"
        }


    # Nouvelles regles multilingues.
    for language, patterns in (
        ADDITIONAL_EMERGENCY_PATTERNS.items()
    ):

        for pattern in patterns:

            if re.search(pattern, normalized):

                return {
                    "emergency_detected": True,
                    "source": (
                        language + "_extended_patterns"
                    ),
                }

    # Reutilisation des regles Arabizi existantes.
    arabizi = check_arabizi_safety(normalized)

    if arabizi.get("reason") == "possible_emergency":

        return {
            "emergency_detected": True,
            "source": "existing_arabizi_safety",
        }

    # Conservation des anciennes detections.
    return _legacy_multilingual_emergency(text)



if __name__ == "__main__":
    examples = [
        "I cannot breathe and need an MRI.",
        "I have severe chest pain.",
        "I am bleeding heavily.",
        "I lost consciousness yesterday.",
        "I want to book a knee MRI.",
        "What are your opening hours?",
    ]

    print("=== TEST URGENCES MULTILINGUES ===")

    for sentence in examples:
        result = detect_multilingual_emergency(sentence)
        print("\nPhrase :", sentence)
        print("Resultat :", result)
