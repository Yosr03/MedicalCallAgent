import re
from src.safety.multilingual_emergency import detect_multilingual_emergency


INTENT_PATTERNS = {
    "book_appointment": [
        r"\bbook\b",
        r"\bschedule\b",
        r"\bmake an appointment\b",
        r"\bnew appointment\b",
        r"\bi need an? (?:mri|ct scan|x-ray|ultrasound)\b",
        r"\bi want an? (?:mri|ct scan|x-ray|ultrasound)\b",
    ],
    "cancel_appointment": [
        r"\bcancel\b",
        r"\bcancellation\b",
    ],
    "reschedule_appointment": [
        r"\breschedule\b",
        r"\bpostpone\b",
        r"\bchange (?:the |my )?(?:date|appointment)\b",
        r"\bmove my appointment\b",
    ],
    "ask_information": [
        r"\bdocuments?\b",
        r"\bwhat should i bring\b",
        r"\bwhere\b",
        r"\baddress\b",
        r"\bopening hours\b",
        r"\bwhat time\b",
        r"\bhow long\b",
        r"\bfast(?:ing)?\b",
        r"\bpreparation\b",
    ],
    "human_transfer": [
        r"\bhuman\b",
        r"\bsecretary\b",
        r"\breceptionist\b",
        r"\boperator\b",
        r"\bspeak (?:to|with) (?:a |an )?(?:person|agent)\b",
    ],
}


def detect_intents(text):
    if not isinstance(text, str) or not text.strip():
        return {
            "intents": [],
            "status": "needs_clarification"
        }

    normalized = text.casefold().strip()

    # L'urgence prime sur toutes les autres intentions.
    emergency = detect_multilingual_emergency(text)

    if emergency["emergency_detected"]:
        return {
            "intents": ["emergency"],
            "status": "emergency_handoff"
        }

    detected = []

    for intent, patterns in INTENT_PATTERNS.items():
        if any(re.search(pattern, normalized) for pattern in patterns):
            detected.append(intent)

    # Les negations doivent etre traitees avant toute action.
    negated_actions = [
        r"\b(?:do not|don't|dont|never)\s+(?:want to\s+)?(?:cancel|book|reschedule)\b",
        r"\b(?:i am not|i'm not)\s+(?:canceling|cancelling|booking|rescheduling)\b",
        r"\b(?:no need to|without)\s+(?:cancel|book|reschedule)\b",
    ]

    if any(re.search(pattern, normalized) for pattern in negated_actions):
        return {
            "intents": detected,
            "status": "needs_clarification",
            "automatic_action_allowed": False
        }

    if not detected:
        return {
            "intents": [],
            "status": "needs_clarification",
            "automatic_action_allowed": False
        }

    return {
        "intents": detected,
        "status": "detected",
        "automatic_action_allowed": False
    }


if __name__ == "__main__":
    examples = [
        "I want to book a knee MRI appointment.",
        "I want to book an MRI and know which documents to bring.",
        "Please cancel my appointment and tell me your opening hours.",
        "I need to reschedule my CT scan.",
        "I want to speak with a human agent.",
        "I do not want to cancel my appointment.",
        "I cannot breathe and need an MRI.",
    ]

    print("=== TEST CLASSIFICATION MULTI-INTENTIONS ===")

    for sentence in examples:
        print("\nPhrase :", sentence)
        print("Resultat :", detect_intents(sentence))
