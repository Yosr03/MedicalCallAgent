from src.exam_matching.matcher import recognize_exam
from src.exam_matching.decision import (
    decide_match,
    validate_laterality
)
from src.exam_matching.ambiguity_guard import detect_ambiguity
from src.exam_matching.confusable_checker import check_candidate_confusion
from src.exam_matching.catalogue_cache import get_catalogue


def resolve_exam_with_fallback(text, agent):

    decision = decide_match(text)

    def safe_result(result, calls=0, **extra):
        return {
            **result,
            **extra,
            "llm_calls_this_turn": calls,
            "requires_confirmation": True,
            "booking_authorized": False,
            "automatic_action_allowed": False
        }

    if decision["status"] == "matched":
        return safe_result(
            decision,
            source="gazetteer"
        )

    if detect_ambiguity(text) is not None:
        return safe_result(
            decision,
            source="ambiguity_guard"
        )

    recognition = recognize_exam(text)

    if recognition.get("status") != "candidates_only":
        return safe_result(decision, source="gazetteer_guard")

    if not recognition.get("modality") or not recognition.get("region"):
        return safe_result(decision, source="missing_information")

    candidates = recognition.get("candidates", [])
    laterality = recognition.get("laterality")

    if not candidates:
        return safe_result(decision, source="no_candidates")


    candidate_ids = {c["exam_id"] for c in candidates}

    # Conservative protection for distinct coronary protocols.
    if {"EX125", "EX126"}.issubset(candidate_ids):
        return safe_result(
            decision,
            source="protocol_confusion_guard"
        )

    # A lexical suggestion must not become a medical decision.
    if recognition.get("suggestion_only", False):
        return safe_result(
            decision,
            source="gazetteer_protocol_suggestion"
        )

    eligible = []

    for candidate in candidates:

        valid, _ = validate_laterality(
            candidate["exam_id"],
            laterality
        )

        if valid and float(candidate.get("score") or 0) >= 70:
            eligible.append(candidate)

    if not eligible:
        return safe_result(decision, source="eligibility_guard")

    if check_candidate_confusion(
        [c["exam_id"] for c in candidates]
    ):
        return safe_result(decision, source="confusable_guard")

    eligible = eligible[:5]

    context = {
        "stage": "exam_candidate_selection",
        "allowed_candidates": eligible,
        "modality": recognition["modality"],
        "region": recognition["region"],
        "laterality": laterality,
        "appointment_confirmed": False,
        "task": (
            "Select an exact exam_id from allowed_candidates "
            "only if explicitly supported by the patient text. "
            "Otherwise return null. Never infer a protocol."
        )
    }

    before = agent.calls

    try:
        generated = agent.generate(text, context=context)
    except Exception:
        return safe_result(
            decision,
            agent.calls - before,
            source="llm_error"
        )

    calls = agent.calls - before

    if calls != 1 or generated.get("status") != "success":
        return safe_result(decision, calls, source="llm_error")

    data = generated.get("data", {})
    proposed = data.get("exam")

    allowed = {
        c["exam_id"]: c for c in eligible
    }

    if not isinstance(proposed, str) or proposed not in allowed:
        return safe_result(
            decision, calls, source="llm_rejected"
        )

    catalogue = get_catalogue()

    rows = catalogue[
        catalogue["exam_id"] == proposed
    ]

    if len(rows) != 1:
        return safe_result(
            decision, calls, source="catalogue_guard"
        )

    row = rows.iloc[0]

    if (
        row["modality"] != recognition["modality"]
        or row["region"] != recognition["region"]
    ):
        return safe_result(
            decision, calls, source="catalogue_conflict"
        )

    entities = data.get("entities") or {}

    sides = {
        "right": "Droite",
        "droite": "Droite",
        "droit": "Droite",
        "left": "Gauche",
        "gauche": "Gauche",
        "bilateral": "Bilat\u00e9rale",
        "bilaterale": "Bilat\u00e9rale"
    }

    proposed_side = entities.get("laterality")

    if proposed_side is not None:
        side = sides.get(str(proposed_side).lower())
        if side is None or side != laterality:
            return safe_result(
                decision, calls, source="laterality_conflict"
            )
    elif laterality is not None:
        return safe_result(
            decision, calls, source="missing_laterality"
        )

    return safe_result(
        {
            "status": "clarification",
            "reason": "LLM candidate requires explicit confirmation",
            "exam": allowed[proposed],
            "laterality": laterality
        },
        calls,
        source="llm_fallback",
        candidate_proposed=True
    )
