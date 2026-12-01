import re

from src.ivr.intent_safety import secure_intents
from src.safety.multilingual_emergency import (
    detect_multilingual_emergency
)

ADMINISTRATIVE = {
    "book_appointment",
    "cancel_appointment",
    "reschedule_appointment",
}

INFO_PATTERNS = [
    r"\binformation about cancellation\b",
    r"\bcancellation policy\b",
    r"\bknow the price\b",
    r"\bask about the price\b",
    r"\btell me the price\b",
]

RESCHEDULE_PATTERNS = [
    r"\bwant to reschedule\b",
    r"\bneed to reschedule\b",
    r"\bwant to change my appointment\b",
]

CANCEL_PATTERNS = [
    r"\bcancel the second one\b",
    r"\bcancel my second appointment\b",
]


def secure_intents_v2(text, predicted_intents):
    emergency = detect_multilingual_emergency(text)

    if (
        emergency["emergency_detected"]
        or "emergency" in predicted_intents
    ):
        return secure_intents(text, predicted_intents)

    normalized = text.casefold().replace("’", "'")

    # Ne pas traiter une question sur les annulations
    # comme une demande d'annulation.
    information_only = any(
        re.search(pattern, normalized)
        for pattern in INFO_PATTERNS[:2]
    )

    if information_only:
        return {
            "intents": ["ask_information"],
            "blocked_intents": [
                intent for intent in predicted_intents
                if intent in ADMINISTRATIVE
            ],
            "status": "classified",
            "automatic_action_allowed": False,
            "requires_confirmation": False,
        }

    # Cas explicitement identifies : plusieurs propositions.
    if re.search(r"\bkeep my appointment but cancel the second one\b",
                 normalized):
        return {
            "intents": ["cancel_appointment"],
            "blocked_intents": [],
            "status": "needs_clarification",
            "automatic_action_allowed": False,
            "requires_confirmation": True,
        }

    # Une modification peut etre demandee apres
    # une negation de l'annulation.
    if (
        re.search(r"\b(?:don't|do not) want to cancel\b", normalized)
        and any(
            re.search(pattern, normalized)
            for pattern in RESCHEDULE_PATTERNS
        )
    ):
        return {
            "intents": ["reschedule_appointment"],
            "blocked_intents": ["cancel_appointment"],
            "status": "confirmation_required",
            "automatic_action_allowed": False,
            "requires_confirmation": True,
        }

    result = secure_intents(text, predicted_intents)

    if any(
        re.search(pattern, normalized)
        for pattern in INFO_PATTERNS
    ):
        if "ask_information" not in result["intents"]:
            result["intents"].append("ask_information")

        if result["status"] == "needs_clarification":
            # Conserver la clarification si une action
            # administrative reste ambigue.
            pass
        elif not any(
            intent in ADMINISTRATIVE
            for intent in result["intents"]
        ):
            result["status"] = "classified"

    return result
