import re

from src.orchestration.confirmation_interpreter import (
    interpret_confirmation
)


def normalize(text):
    return re.sub(r"\s+", " ", text.lower().strip())


def detect_confirmation_interruption(text):
    if not isinstance(text, str) or not text.strip():
        return {
            "action": "clarify",
            "reason": "empty_input",
        }

    value = normalize(text)

    # Les urgences sont gerees en amont par ConversationRouter.
    # Ce module ne doit jamais autoriser une reservation.

    human_patterns = [
        r"\bspeak to (a |an )?(human|person|operator|agent)\b",
        r"\btalk to (a |an )?(human|person|operator|agent)\b",
        r"\breal person\b",
        r"\bparler (a|à) (un |une )?(humain|personne|agent|operateur|opérateur)\b",
    ]

    if any(re.search(p, value) for p in human_patterns):
        return {
            "action": "human_handoff",
            "reason": "explicit_human_request",
        }

    change_patterns = [
        r"\binstead\b",
        r"\bdifferent (exam|examination)\b",
        r"\banother (exam|examination)\b",
        r"\bchange the (exam|examination)\b",
        r"\bwrong exam\b",
        r"\bautre examen\b",
        r"\bchanger (l'examen|examen)\b",
    ]

    if any(re.search(p, value) for p in change_patterns):
        return {
            "action": "change_exam",
            "reason": "explicit_exam_change",
        }

    confirmation = interpret_confirmation(text)

    if confirmation["decision"] == "confirmed":
        return {
            "action": "confirm",
            "reason": "explicit_confirmation",
        }

    if confirmation["decision"] == "rejected":
        return {
            "action": "reject",
            "reason": "explicit_rejection",
        }

    return {
        "action": "clarify",
        "reason": "ambiguous_confirmation",
    }
