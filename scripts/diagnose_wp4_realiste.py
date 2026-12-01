from pathlib import Path
import csv

import src.exam_matching.catalogue_cache as cc
import src.exam_matching.rules_cache as rc
from src.exam_matching.matcher import (
    recognize_exam,
    detect_modality,
    detect_region,
    detect_laterality,
)
from src.exam_matching.decision import decide_match

root = Path("data/exams")

cc.CATALOGUE_PATH = (
    root / "catalogue_examens_preview_180.csv"
).resolve()

rc.RULES_PATH = (
    root / "laterality_rules_preview_180.csv"
).resolve()

cc.clear_catalogue_cache()
rc.clear_rules_cache()

catalogue = cc.get_catalogue().set_index("exam_id")

with (root / "resultats_wp4_realiste_100.csv").open(
    encoding="utf-8-sig", newline=""
) as f:
    rows = list(csv.DictReader(f))

print("\n=== DIAGNOSTIC WP4 ===")

for row in rows:
    if row["type"] != "identification":
        continue

    expected = row["expected_exam_id"]
    top1 = row["top1"]
    status = row["decision_status"]
    chosen = row["decision_exam_id"]

    if top1 == expected and status == "matched" and chosen == expected:
        continue

    phrase = row["phrase"]
    recognition = recognize_exam(phrase)
    decision = decide_match(phrase)

    print("\n" + "=" * 65)
    print("PHRASE :", phrase)
    print("ATTENDU :", expected)

    if expected in catalogue.index:
        print("EXAMEN :", catalogue.loc[expected, "exam_name"])

    print("MODALITES :", detect_modality(phrase))
    print("REGIONS :", detect_region(phrase))
    print("LATERALITES :", detect_laterality(phrase))
    print("TOP1 :", top1 or "AUCUN")
    print("STATUT :", status)
    print("DECISION :", chosen or "AUCUNE")
    print("RAISON :", decision.get("reason", "Non fournie"))

    print("CANDIDATS :")
    for candidate in recognition.get("candidates", [])[:3]:
        print(
            candidate.get("exam_id"),
            candidate.get("exam_name"),
            candidate.get("score")
        )

print("\n=== FIN DU DIAGNOSTIC ===")
