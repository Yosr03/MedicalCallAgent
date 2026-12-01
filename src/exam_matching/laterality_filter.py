
from pathlib import Path
import pandas as pd
from src.exam_matching.catalogue_cache import get_catalogue
from src.exam_matching.rules_cache import get_laterality_rules

ROOT = Path(__file__).resolve().parents[2]

CATALOGUE = ROOT / "data/exams/catalogue_examens.csv"




def filter_by_laterality(candidates, laterality):
    if laterality is None:
        return []

    catalogue = get_catalogue()
    rules = get_laterality_rules()

    explicit_matches = []
    generic_matches = []

    for candidate in candidates:
        exam_id = candidate["exam_id"]

        exam_rows = catalogue[
            catalogue["exam_id"] == exam_id
        ]

        rule_rows = rules[
            rules["exam_id"] == exam_id
        ]

        if exam_rows.empty or rule_rows.empty:
            continue

        exam = exam_rows.iloc[0]
        rule = rule_rows.iloc[0]

        allowed = str(
            rule["allowed_lateralities"]
        ).split("|")

        if laterality not in allowed:
            continue

        exam_laterality = exam["laterality"]

        if exam_laterality == laterality:
            explicit_matches.append(candidate)

        elif exam_laterality == "À préciser":
            generic_matches.append(candidate)

    # Priorité aux examens explicitement latéralisés
    if explicit_matches:
        return explicit_matches

    # Sinon, conserver les examens génériques compatibles
    return generic_matches
