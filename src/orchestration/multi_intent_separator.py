import re
from time import perf_counter

from src.safety.multilingual_emergency import (
    detect_multilingual_emergency
)
from src.orchestration.confirmation_interruptions import (
    detect_confirmation_interruption
)
from src.ivr.administrative_coherence import (
    BOOK_PATTERNS,
    CANCEL_PATTERNS,
    RESCHEDULE_PATTERNS,
    INFORMATION_PATTERNS,
    matches,
)


PATTERNS = {
    "book_appointment": BOOK_PATTERNS,
    "cancel_appointment": CANCEL_PATTERNS,
    "reschedule_appointment": RESCHEDULE_PATTERNS,
    "ask_information": INFORMATION_PATTERNS,
}

ROUTES = {
    "book_appointment": "booking_flow",
    "cancel_appointment": "cancellation_flow",
    "reschedule_appointment": "rescheduling_flow",
    "ask_information": "faq_flow",
}

SEPARATOR = re.compile(
    r"\s*,?\s+\b(?:and|et)\b\s+"
    r"|\s*;\s*"
    r"|(?<=[?!.])\s+",
    re.IGNORECASE,
)

AMBIGUOUS_SCOPE = re.compile(
    r"\b(?:not|never|without|no|cannot|"
    r"but|instead|unless|except|although|"
    r"already|previously|what if|"
    r"what happens|what would happen)\b"
    r"|\b\w+n't\b",
    re.IGNORECASE,
)

MEDICAL_SCOPE = re.compile(
    r"\b(?:pregnant|pregnancy|pacemaker|"
    r"allergy|allergic|contraindication|"
    r"contrast|injection|dangerous|"
    r"side effects|safe for me|"
    r"medical advice|diagnosis)\b",
    re.IGNORECASE,
)

BILATERAL_SCOPE = re.compile(
    r"\b(?:right and left|left and right|"
    r"both knees|both shoulders|bilateral)\b",
    re.IGNORECASE,
)

MODALITY = re.compile(
    r"\b(?:mri|ct scan|scanner|scan|"
    r"x-ray|ultrasound|mammogram|"
    r"examination)\b",
    re.IGNORECASE,
)

INFORMATION_PREFIX = re.compile(
    r"^(?:"
    r"(?:i\s+)?(?:want|need|would like)\s+to\s+"
    r")?(?:know|check|learn about|"
    r"find out|ask about|tell me)\b",
    re.IGNORECASE,
)

INFORMATION_EXTRA = [
    r"\b(?:where|when)\s+(?:is|are|do|does|can)\b",
    r"\b(?:what|which)\s+documents\b",
    r"\b(?:clinic|centre|center)\s+(?:location|address)\b",
    r"\b(?:available|availability|free slots)\b",
    r"\b(?:your|the)\s+(?:schedules?|hours)\b",
    r"\b(?:how to get|how do i get)\b",
    r"\b(?:directions|opening hours|documents)\b",
]

BOOK_EXTRA = [
    r"\b(?:want|need|would like)\b.{0,70}"
    r"\b(?:mri|ct scan|x-ray|ultrasound|mammogram)\b",
    r"^(?:please\s+)?book\b",
]



FAQ_REFORMULATIONS = {
    "know your opening hours":
        "What are your opening hours?",
    "know your schedule":
        "What are your opening hours?",
    "tell me your opening hours":
        "What are your opening hours?",
    "tell me your schedule":
        "What are your opening hours?",
    "know which documents to bring":
        "What documents should I bring?",
    "know what documents to bring":
        "What documents should I bring?",
    "i want to know your opening hours":
        "What are your opening hours?",
    "i would like to know your opening hours":
        "What are your opening hours?",
}


def reformulate_faq_segment(text):

    if not isinstance(text, str):
        return text

    key = re.sub(
        r"\s+", " ", text.casefold()
    ).strip(" ?.!,")

    key = key.replace("\u2019", "'")

    key = re.sub(
        r"^i'd\s+like\b",
        "i would like",
        key
    )

    if re.fullmatch(
        r"(?:(?:i\s+)?(?:want|need|would like)\s+to\s+)?"
        r"(?:know|check|find out|learn about|tell me)"
        r"\s+your\s+(?:opening\s+hours|hours|schedules?)",
        key
    ):
        return "What are your opening hours?"

    if re.fullmatch(
        r"what\s+are\s+your\s+"
        r"(?:opening\s+hours|hours|schedules?)",
        key
    ):
        return "What are your opening hours?"

    return FAQ_REFORMULATIONS.get(key, text)


class MultiIntentSeparator:


    def separate(self, text, expected_intents):

        start = perf_counter()

        result = {
            "status": "needs_clarification",
            "reason": None,
            "tasks": [],
            "booking_authorized": False,
            "automatic_action_allowed": False,
        }

        def finish(status, reason, tasks=None):
            result["status"] = status
            result["reason"] = reason
            result["tasks"] = tasks or []
            result["latency_ms"] = round(
                (perf_counter() - start) * 1000, 3
            )
            return result

        if not isinstance(text, str) or not text.strip():
            return finish(
                "needs_clarification",
                "empty_request"
            )

        text = text.replace("\u2019", "'").strip()
        expected = set(expected_intents or [])

        # Global safety before segmentation.

        if (
            detect_multilingual_emergency(text)
            ["emergency_detected"]
            or "emergency" in expected
        ):
            return finish(
                "emergency_handoff",
                "emergency_priority"
            )

        if (
            detect_confirmation_interruption(text)
            ["action"] == "human_handoff"
            or "human_transfer" in expected
        ):
            return finish(
                "human_handoff_requested",
                "human_priority"
            )

        if MEDICAL_SCOPE.search(text):
            return finish(
                "human_handoff_requested",
                "medical_question"
            )

        if not expected or not expected <= set(ROUTES):
            return finish(
                "needs_clarification",
                "unsupported_intents"
            )

        # Do not resolve negation or conflicting scope
        # by splitting the sentence blindly.

        if AMBIGUOUS_SCOPE.search(text):
            return finish(
                "needs_clarification",
                "ambiguous_scope"
            )

        if BILATERAL_SCOPE.search(text):
            return finish(
                "needs_clarification",
                "ambiguous_laterality"
            )

        parts = [
            part.strip(" ,;.!?")
            for part in SEPARATOR.split(text)
            if part.strip(" ,;.!?")
        ]

        if len(parts) > 3:
            return finish(
                "needs_clarification",
                "too_many_segments"
            )

        tasks = []

        for part in parts:

            normalized = part.casefold()

            # Expand the contraction for intent detection only.
            # Preserve the original segment in the task.
            normalized = re.sub(
                r"\bi'd\s+like\b",
                "i would like",
                normalized
            )

            evidence = {
                intent
                for intent, patterns in PATTERNS.items()
                if matches(normalized, patterns)
            }

            if matches(normalized, INFORMATION_EXTRA):
                evidence.add("ask_information")

            if matches(normalized, BOOK_EXTRA):
                evidence.add("book_appointment")

            # Informational questions about availability
            # are not booking instructions.

            if (
                INFORMATION_PREFIX.search(normalized)
                or re.match(
                    r"^(?:is|are|when|where|what|which|how)\b",
                    normalized
                )
            ):
                if "ask_information" in evidence:
                    evidence.discard("book_appointment")

            # STEP123_CONTROLLED_FAQ_SEGMENT
            faq_segment = normalized.strip(" ,;.!?")
            faq_segment = faq_segment.replace("\u2019", "'")

            controlled_faq = re.fullmatch(
                r"(?:(?:what are|what is|where is|"
                r"i would like to know|i want to know|"
                r"know|tell me|"
                r"quels sont|quelle est|connaitre|"
                r"conna\u00eetre|je voudrais connaitre)"
                r"\s+)?"
                r"(?:(?:your|the|vos|votre|les|l')\s*)?"
                r"(?:opening hours|business hours|"
                r"hours of operation|hours|address|"
                r"location|horaires|horaires d'ouverture|"
                r"adresse)",
                faq_segment
            )

            if controlled_faq:
                evidence.add("ask_information")

            if len(evidence) != 1:
                return finish(
                    "needs_clarification",
                    "unresolved_segment"
                )

            intent = next(iter(evidence))

            if intent not in expected:
                return finish(
                    "needs_clarification",
                    "unexpected_segment_intent"
                )

            tasks.append({
                "intent": intent,
                "route": ROUTES[intent],
                "status": "pending",
                "request": (
                    reformulate_faq_segment(part)
                    if intent == "ask_information"
                    else part
                ),
                "original_segment": part,
            })

        observed = {
            task["intent"] for task in tasks
        }

        if observed != expected:
            return finish(
                "needs_clarification",
                "missing_expected_intent"
            )

        # Multiple administrative targets require
        # explicit resolution before any action.

        for intent in (
            "book_appointment",
            "cancel_appointment",
            "reschedule_appointment",
        ):
            if sum(
                task["intent"] == intent
                for task in tasks
            ) > 1:
                return finish(
                    "needs_clarification",
                    "multiple_administrative_targets"
                )

        return finish(
            "separated",
            "controlled_segmentation",
            tasks
        )
