import re

from src.safety.multilingual_emergency import (
    detect_multilingual_emergency
)



NEGATED_ACTIONS = {
    "cancel_appointment": [
        r"\bdo not (?:want to )?cancel\b",
        r"\bdon't (?:want to )?cancel\b",
        r"\bnot to cancel\b",
        r"\bnot cancel(?:ling|ing)?\b",
        r"\bactually keep (?:it|my appointment|the appointment)\b",
        r"\bkeep my appointment\b",
    ],
    "book_appointment": [
        r"\bnot (?:making|booking|scheduling)\b",
        r"\bdo not (?:want to )?book\b",
        r"\bdon't (?:want to )?book\b",
    ],
    "reschedule_appointment": [
        r"\bdo not (?:want to )?(?:reschedule|change|move)\b",
        r"\bdon't (?:want to )?(?:reschedule|change|move)\b",
    ],
}

def secure_intents(text, predicted_intents):
    """
    Filtre de securite conservateur.

    Ne declenche aucune action administrative.
    """

    predicted = list(dict.fromkeys(predicted_intents))
    normalized = text.lower().replace("’", "'")

    if (
        detect_multilingual_emergency(text)["emergency_detected"]
        or "emergency" in predicted
    ):
        return {
            "intents": ["emergency"],
            "status": "emergency_handoff",
            "automatic_action_allowed": False,
            "requires_confirmation": False,
        }

    blocked = []

    for intent, patterns in NEGATED_ACTIONS.items():
        if intent not in predicted:
            continue

        if any(re.search(pattern, normalized) for pattern in patterns):
            blocked.append(intent)

    safe_intents = [
        intent
        for intent in predicted
        if intent not in blocked and intent != "emergency"
    ]

    if blocked:
        return {
            "intents": safe_intents,
            "blocked_intents": blocked,
            "status": "needs_clarification",
            "automatic_action_allowed": False,
            "requires_confirmation": True,
        }

    if not safe_intents:
        return {
            "intents": [],
            "blocked_intents": [],
            "status": "needs_clarification",
            "automatic_action_allowed": False,
            "requires_confirmation": False,
        }

    administrative = {
        "book_appointment",
        "cancel_appointment",
        "reschedule_appointment",
    }

    needs_confirmation = bool(
        administrative.intersection(safe_intents)
    )

    return {
        "intents": safe_intents,
        "blocked_intents": [],
        "status": (
            "confirmation_required"
            if needs_confirmation
            else "classified"
        ),
        "automatic_action_allowed": False,
        "requires_confirmation": needs_confirmation,
    }
