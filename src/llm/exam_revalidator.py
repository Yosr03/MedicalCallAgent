
import re
import unicodedata

from src.exam_matching.decision import decide_match
from src.exam_matching.catalogue_cache import get_catalogue


def normalize(text):

    text = unicodedata.normalize("NFKD", str(text).lower())
    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
    )

    return " ".join(text.split())


def revalidate_exam(patient_text_fr, llm_data, translate_en_to_fr=None):

    def result(status, reason, exam=None):

        return {
            "status": status,
            "reason": reason,
            "exam": exam,
            "requires_confirmation": True,
            "booking_authorized": False,
            "automatic_action_allowed": False
        }

    reference = decide_match(patient_text_fr)

    if reference["status"] != "matched":

        return result(
            "clarification",
            reference.get("reason", "Unresolved patient request")
        )

    if not isinstance(llm_data, dict):

        return result("rejected", "Invalid LLM output")

    proposed = llm_data.get("exam")

    if not isinstance(proposed, str) or not proposed.strip():

        return result("clarification", "Missing LLM examination")

    expected = reference["exam"]["exam_id"]

    catalogue = get_catalogue()

    if re.fullmatch(r"EX[0-9]+", proposed.strip().upper()):

        proposed_id = proposed.strip().upper()

    else:

        proposed_text = proposed

        if translate_en_to_fr is not None:
            proposed_text = translate_en_to_fr(proposed)

        candidate = decide_match(proposed_text)

        if candidate["status"] != "matched":

            return result(
                "rejected",
                "LLM examination not resolved by gazetteer"
            )

        proposed_id = candidate["exam"]["exam_id"]

    rows = catalogue[
        catalogue["exam_id"] == proposed_id
    ]

    if len(rows) != 1:

        return result("rejected", "Unknown examination ID")

    if proposed_id != expected:

        return result(
            "rejected",
            "LLM examination contradicts patient request"
        )

    entities = llm_data.get("entities", {})

    if not isinstance(entities, dict):

        return result("rejected", "Invalid entities")

    expected_side = reference.get("laterality")
    proposed_side = entities.get("laterality")

    sides = {
        "right": "right",
        "droit": "right",
        "droite": "right",
        "left": "left",
        "gauche": "left",
        "bilateral": "bilateral",
        "bilaterale": "bilateral",
        "bilat\u00e9ral": "bilateral",
        "bilat\u00e9rale": "bilateral",
        "both sides": "bilateral"
    }

    if proposed_side is not None:

        side = sides.get(normalize(proposed_side))
        reference_side = sides.get(normalize(expected_side))

        if side is None or side != reference_side:

            return result("rejected", "Laterality contradiction")

    if expected_side and not proposed_side:

        return result("clarification", "Missing LLM laterality")

    return result(
        "validated",
        "Examination agrees with gazetteer",
        reference["exam"]
    )
