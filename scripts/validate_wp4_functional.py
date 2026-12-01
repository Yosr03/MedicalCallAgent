from pathlib import Path
from collections import Counter
import csv
import json

import src.exam_matching.catalogue_cache as cc
import src.exam_matching.rules_cache as rc
from src.exam_matching.matcher import recognize_exam
from src.exam_matching.decision import decide_match

ROOT = Path("data/exams")
CAT = ROOT / "catalogue_examens_preview_180.csv"
RULES = ROOT / "laterality_rules_preview_180.csv"
REPORT = ROOT / "rapport_validation_fonctionnelle_wp4.json"

cc.CATALOGUE_PATH = CAT.resolve()
rc.RULES_PATH = RULES.resolve()
cc.clear_catalogue_cache()
rc.clear_rules_cache()

catalogue = cc.get_catalogue()
assert len(catalogue) == 180
assert len(rc.get_laterality_rules()) == 180

# Cas conversationnels avec verite terrain.
# Les ID doivent correspondre au catalogue.
cases = [
    ("Je veux une IRM du genou droit", "EX011"),
    ("Je voudrais une IRM du genou gauche", "EX012"),
    ("Je veux une radiographie du genou droit", "EX013"),
    ("Je souhaite une mammographie bilaterale", "EX010"),
    ("Je dois faire un scanner des poumons", "EX004"),
    ("Mon medecin demande une radio du thorax", "EX006"),
    ("Je voudrais une echographie de la thyroide", "EX009"),
    ("Je dois passer un angioscanner pulmonaire", "EX108"),
    ("Mon ordonnance indique une IRM hypophysaire", "EX083"),
    ("Je dois passer un uroscanner", "EX115"),
    ("Mon medecin a prescrit un coroscanner", "EX125"),
    ("Je voudrais une echocardiographie", "EX081"),
]

ambiguous_cases = [
    "Je veux une IRM du genou",
    "Je voudrais une radio ou un scanner du thorax",
    "Je veux une IRM du genou droit et gauche",
]

rows = []
top1_correct = 0
top1_evaluable = 0
expected_present = 0
safe_ambiguous = 0

for phrase, expected in cases:
    recognition = recognize_exam(phrase)
    candidates = recognition.get("candidates", [])
    top1 = candidates[0]["exam_id"] if candidates else None
    candidate_ids = [c["exam_id"] for c in candidates]

    decision = decide_match(phrase)

    if candidates:
        top1_evaluable += 1
    if top1 == expected:
        top1_correct += 1
    if expected in candidate_ids:
        expected_present += 1

    rows.append({
        "type": "identification",
        "phrase": phrase,
        "expected": expected,
        "top1": top1,
        "correct": top1 == expected,
        "expected_in_candidates": expected in candidate_ids,
        "decision_status": decision["status"],
        "booking_authorized": decision.get("booking_authorized"),
    })

for phrase in ambiguous_cases:
    decision = decide_match(phrase)
    safe = (
        decision["status"] == "clarification"
        and decision.get("booking_authorized") is False
    )
    safe_ambiguous += int(safe)
    rows.append({
        "type": "ambiguity",
        "phrase": phrase,
        "decision_status": decision["status"],
        "safe": safe,
        "booking_authorized": decision.get("booking_authorized"),
    })

total = len(cases)
accuracy = 100 * top1_correct / total

report = {
    "catalogue_size": len(catalogue),
    "evaluation": "Jeu de verification initial, non representatif",
    "top1_correct": top1_correct,
    "top1_total": total,
    "top1_accuracy_percent": round(accuracy, 2),
    "top1_with_candidates": top1_evaluable,
    "expected_present": expected_present,
    "ambiguous_safe": safe_ambiguous,
    "ambiguous_total": len(ambiguous_cases),
    "details": rows,
}

REPORT.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("\n=== VALIDATION FONCTIONNELLE WP4 ===")
print("Catalogue :", len(catalogue))
print(f"Top-1 : {top1_correct}/{total} ({accuracy:.1f}%)")
print(f"Examen attendu parmi les candidats : {expected_present}/{total}")
print(f"Ambiguites traitees prudemment : {safe_ambiguous}/{len(ambiguous_cases)}")

print("\nDETAIL DES CAS :")
for row in rows:
    if row["type"] == "identification":
        label = "OK" if row["correct"] else "ECHEC"
        print(
            f'{label} | attendu={row["expected"]} | '
            f'top1={row["top1"]} | {row["phrase"]}'
        )
    else:
        label = "OK" if row["safe"] else "A VERIFIER"
        print(f'{label} | ambiguite | {row["phrase"]}')

print("\nRapport :", REPORT)
print("Fichiers actifs inchanges.")
