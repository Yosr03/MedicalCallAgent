
from pathlib import Path

import pandas as pd

from src.exam_matching.matcher import recognize_exam
from src.exam_matching.laterality_filter import filter_by_laterality

from src.exam_matching.ambiguity_guard import detect_ambiguity
from src.exam_matching.confusable_checker import check_candidate_confusion
from src.exam_matching.rules_cache import get_laterality_rules

ROOT = Path(__file__).resolve().parents[2]
RULES_PATH = ROOT / "data/exams/laterality_rules.csv"


def validate_laterality(exam_id, laterality):
    rules = get_laterality_rules()
    exam_rules = rules[rules["exam_id"] == exam_id]

    if exam_rules.empty:
        return False, "Règles de latéralité absentes"

    rule = exam_rules.iloc[0]
    required = rule["laterality_required"] == True

    if required and laterality is None:
        return False, "Latéralité non précisée"

    allowed = str(rule["allowed_lateralities"]).split("|")

    if laterality is not None and laterality not in allowed:
        return False, "Latéralité incompatible avec le catalogue"

    return True, None


def clarification(reason, exam=None):
    return {
        "status": "clarification",
        "reason": reason,
        "exam": exam,
        "booking_authorized": False,
    }



def decide_match(patient_text):
    ambiguity = detect_ambiguity(patient_text)

    if ambiguity is not None:
        return clarification(ambiguity)

    result = recognize_exam(patient_text)

    if result["status"] == "clarification":
        return clarification(result.get("reason"))

    # Une suggestion lexicale ne confirme pas
    # le protocole médical demandé.
    if result.get("suggestion_only", False):
        return clarification(
            "Examen probable : protocole à confirmer",
            result.get("candidates", [None])[0]
        )

    candidates = result.get("candidates", [])

    if not candidates:
        return clarification("Aucun examen identifié")

    laterality = result.get("laterality")

    if laterality is not None:
        candidates = filter_by_laterality(
            candidates, laterality
        )

        if not candidates:
            return clarification(
                "Aucun examen compatible avec la latéralité"
            )

        # Conserver le comportement existant pour
        # les examens explicitement latéralisés.
        candidate_ids = [
            candidate["exam_id"]
            for candidate in candidates
        ]

        if check_candidate_confusion(candidate_ids):
            return clarification(
                "Plusieurs examens confusables possibles"
            )

        if len(candidates) != 1:
            return clarification("Plusieurs examens possibles")

        candidate = candidates[0]

    else:
        # Sans latéralité, consulter les règles propres
        # à chaque examen plutôt que demander un côté
        # systématiquement.
        rules = get_laterality_rules()

        eligible = []

        for candidate in candidates:
            exam_id = candidate["exam_id"]

            rows = rules[rules["exam_id"] == exam_id]

            if rows.empty:
                continue

            rule = rows.iloc[0]

            required = bool(rule["laterality_required"])

            allowed = str(
                rule["allowed_lateralities"]
            ).strip()

            if not required and allowed == "Non applicable":
                eligible.append(candidate)

        if not eligible:
            return clarification("Latéralité à préciser")

        # Ne pas ignorer une paire confusable :
        # on contrôle les candidats initiaux.
        candidate_ids = [
            candidate["exam_id"]
            for candidate in candidates
        ]

        if check_candidate_confusion(candidate_ids):
            return clarification(
                "Plusieurs examens confusables possibles"
            )

        # Un candidat éligible doit aussi être le
        # meilleur candidat du moteur.
        candidate = candidates[0]

        if candidate not in eligible:
            return clarification(
                "Examen ou latéralité à préciser"
            )

        first_score = float(candidate.get("score") or 0)

        second_score = (
            float(candidates[1].get("score") or 0)
            if len(candidates) > 1 else 0.0
        )

        if (
            first_score < 70
            or first_score - second_score < 10
        ):
            return clarification(
                "Plusieurs protocoles possibles"
            )

    valid, reason = validate_laterality(
        candidate["exam_id"], laterality
    )

    if not valid:
        return clarification(reason, candidate)

    return {
        "status": "matched",
        "exam": candidate,
        "modality": result["modality"],
        "region": result["region"],
        "laterality": laterality,
        "requires_confirmation": True,
        "booking_authorized": False,
    }
