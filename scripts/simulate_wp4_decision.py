from pathlib import Path
import csv
import pandas as pd

import src.exam_matching.catalogue_cache as cc
import src.exam_matching.rules_cache as rc
from src.exam_matching.matcher import recognize_exam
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

rules = rc.get_laterality_rules()
catalogue = cc.get_catalogue()

rule_map = rules.set_index("exam_id").to_dict("index")
exam_map = catalogue.set_index("exam_id").to_dict("index")

with (root / "evaluation_wp4_realiste_100.csv").open(
    encoding="utf-8-sig", newline=""
) as f:
    cases = list(csv.DictReader(f))

THRESHOLD = 10.0

results = []
improved = 0
regressed = 0

for case in cases:
    phrase = case["phrase"]
    recognition = recognize_exam(phrase)
    original = decide_match(phrase)

    original_exam = (
        (original.get("exam") or {}).get("exam_id", "")
        if original.get("status") == "matched"
        else ""
    )

    simulated_exam = original_exam
    simulated_status = original.get("status")

    candidates = recognition.get("candidates", [])
    laterality = recognition.get("laterality")

    # La simulation ne remplace jamais une decision
    # deja validee par le moteur.
    if (
        simulated_status == "clarification"
        and recognition.get("status") != "clarification"
        and laterality is None
        and candidates
    ):
        top = candidates[0]
        exam_id = top["exam_id"]

        rule = rule_map.get(exam_id)
        exam = exam_map.get(exam_id)

        if rule and exam:
            required = str(
                rule["laterality_required"]
            ).strip().lower() == "true"

            allowed = str(rule["allowed_lateralities"])

            score1 = float(top.get("score") or 0)
            score2 = (
                float(candidates[1].get("score") or 0)
                if len(candidates) > 1 else 0
            )

            gap = score1 - score2

            # Pas de selection pour les examens lateralises.
            # Pas de selection si le score est trop faible.
            # Pas de selection si les candidats sont proches.
            if (
                not required
                and allowed == "Non applicable"
                and score1 >= 70
                and gap >= THRESHOLD
            ):
                # Simulation seulement : aucune reservation.
                simulated_exam = exam_id
                simulated_status = "matched"

    expected = case["expected_exam_id"]

    old_ok = (
        original_exam == expected
        if case["type"] == "identification"
        else original.get("status") == "clarification"
    )

    new_ok = (
        simulated_exam == expected
        if case["type"] == "identification"
        else simulated_status == "clarification"
    )

    if new_ok and not old_ok:
        improved += 1
    elif old_ok and not new_ok:
        regressed += 1

    results.append({
        "type": case["type"],
        "phrase": phrase,
        "expected": expected,
        "original_status": original.get("status"),
        "original_exam": original_exam,
        "simulated_status": simulated_status,
        "simulated_exam": simulated_exam,
        "old_correct": old_ok,
        "new_correct": new_ok,
    })

identification = [
    r for r in results if r["type"] == "identification"
]

ambiguity = [
    r for r in results if r["type"] == "ambiguity"
]

old_ident = sum(r["old_correct"] for r in identification)
new_ident = sum(r["new_correct"] for r in identification)

old_amb = sum(r["old_correct"] for r in ambiguity)
new_amb = sum(r["new_correct"] for r in ambiguity)

print("\n=== SIMULATION WP4 ===")
print(f"Decisions avant : {old_ident}/70")
print(f"Decisions simulees : {new_ident}/70")
print(f"Clarifications avant : {old_amb}/30")
print(f"Clarifications simulees : {new_amb}/30")
print(f"Cas ameliores : {improved}")
print(f"Regressions : {regressed}")

print("\n=== MODIFICATIONS SIMULEES ===")
for row in results:
    if (
        row["original_status"] != row["simulated_status"]
        or row["original_exam"] != row["simulated_exam"]
    ):
        print(
            f"{row['original_status']} -> "
            f"{row['simulated_status']} "
            f"({row['simulated_exam']}) | "
            f"{row['phrase']}"
        )

output = root / "simulation_decision_wp4.csv"

with output.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0].keys())
    )
    writer.writeheader()
    writer.writerows(results)

print("\nRapport :", output)
print("Moteur actif non modifie.")
