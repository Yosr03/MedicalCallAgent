from pathlib import Path
import csv
import shutil

import src.exam_matching.catalogue_cache as cc
import src.exam_matching.rules_cache as rc
from src.exam_matching.matcher import recognize_exam

root = Path("data/exams")

cc.CATALOGUE_PATH = (
    root / "catalogue_examens_preview_180.csv"
).resolve()
rc.RULES_PATH = (
    root / "laterality_rules_preview_180.csv"
).resolve()

cc.clear_catalogue_cache()
rc.clear_rules_cache()

rules = rc.get_laterality_rules()
rule_map = {
    row["exam_id"]: row
    for _, row in rules.iterrows()
}

source = Path("src/exam_matching/decision.py")
backup = Path("src/exam_matching/decision_before_laterality_fix.py")

if not backup.exists():
    shutil.copy2(source, backup)

with (root / "evaluation_wp4_realiste_100.csv").open(
    encoding="utf-8-sig", newline=""
) as f:
    cases = list(csv.DictReader(f))

report = []

for case in cases:
    if case["type"] != "identification":
        continue

    result = recognize_exam(case["phrase"])
    candidates = result.get("candidates", [])

    top = candidates[0] if candidates else None

    if top is None:
        continue

    exam_id = top["exam_id"]
    rule = rule_map.get(exam_id)

    if rule is None:
        continue

    required = str(
        rule["laterality_required"]
    ).strip().lower() == "true"

    second_score = (
        candidates[1].get("score", 0)
        if len(candidates) > 1 else None
    )

    first_score = top.get("score", 0)

    report.append({
        "phrase": case["phrase"],
        "expected_exam_id": case["expected_exam_id"],
        "top1": exam_id,
        "laterality_required": required,
        "first_score": first_score,
        "second_score": second_score,
        "score_gap": (
            round(first_score - second_score, 2)
            if second_score is not None else None
        ),
    })

output = root / "diagnostic_decision_laterality.csv"

with output.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(report[0].keys()))
    writer.writeheader()
    writer.writerows(report)

print("\n=== DIAGNOSTIC DECISION ===")

for row in report:
    if row["laterality_required"] is False:
        print(
            f"{row['top1']} | "
            f"Score={row['first_score']} | "
            f"Ecart={row['score_gap']} | "
            f"{row['phrase']}"
        )

print("\nRapport :", output)
print("Sauvegarde :", backup)
print("Moteur actif non modifie.")
