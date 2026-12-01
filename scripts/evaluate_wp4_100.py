from pathlib import Path
import csv
import json
import re

import src.exam_matching.catalogue_cache as cc
import src.exam_matching.rules_cache as rc
from src.exam_matching.matcher import recognize_exam
from src.exam_matching.decision import decide_match

ROOT = Path("data/exams")
CAT = ROOT / "catalogue_examens_preview_180.csv"
RULES = ROOT / "laterality_rules_preview_180.csv"
OUTPUT = ROOT / "evaluation_wp4_100.csv"
RESULTS = ROOT / "resultats_wp4_100.csv"
REPORT = ROOT / "rapport_wp4_100.json"

cc.CATALOGUE_PATH = CAT.resolve()
rc.RULES_PATH = RULES.resolve()
cc.clear_catalogue_cache()
rc.clear_rules_cache()

catalogue = cc.get_catalogue()
assert len(catalogue) == 180
assert len(rc.get_laterality_rules()) == 180

# Selection de 20 examens parmi les 180.
selected_ids = [
    "EX001", "EX004", "EX006", "EX009",
    "EX010", "EX011", "EX012", "EX013",
    "EX014", "EX040", "EX063", "EX081",
    "EX083", "EX094", "EX102", "EX108",
    "EX115", "EX119", "EX125", "EX170",
]

selected = catalogue[
    catalogue["exam_id"].isin(selected_ids)
]

assert len(selected) == 20, "Examens manquants"

templates = [
    "Je voudrais faire {exam}.",
    "Mon medecin m'a prescrit {exam}.",
    "Bonjour, je dois passer {exam}.",
    "Est-ce possible de prendre rendez-vous pour {exam} ?",
    "J'ai une ordonnance pour {exam}.",
]

cases = []

for _, exam in selected.iterrows():
    for template in templates:
        cases.append({
            "phrase": template.format(exam=exam["exam_name"]),
            "expected_exam_id": exam["exam_id"],
            "type": "identification",
        })

assert len(cases) == 100

ambiguous_phrases = [
    "Je veux une IRM du genou",
    "Je veux une IRM du genou droit ou gauche",
    "Je veux une IRM du genou droit et une radio du thorax",
    "Je voudrais une radio ou un scanner du thorax",
    "Je ne veux pas une IRM du genou droit",
    "Je crois que c'est une radio du genou droit",
    "Je voulais une IRM du genou gauche finalement droit",
    "Je veux une IRM du genou droit et gauche",
    "Je souhaite une mammographie mais je ne sais pas laquelle",
    "Je veux une radio du genou droit pas gauche",
]

for phrase in ambiguous_phrases:
    cases.append({
        "phrase": phrase,
        "expected_exam_id": "",
        "type": "ambiguity",
    })

with OUTPUT.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["phrase", "expected_exam_id", "type"]
    )
    writer.writeheader()
    writer.writerows(cases)

results = []
correct = 0
matched_correct = 0
unsafe = 0
ambiguity_safe = 0

for case in cases:
    phrase = case["phrase"]
    recognition = recognize_exam(phrase)
    candidates = recognition.get("candidates", [])
    top1 = candidates[0]["exam_id"] if candidates else None
    decision = decide_match(phrase)
    chosen = (decision.get("exam") or {}).get("exam_id")

    if case["type"] == "identification":
        is_correct = top1 == case["expected_exam_id"]
        correct += int(is_correct)
        matched_correct += int(
            decision["status"] == "matched"
            and chosen == case["expected_exam_id"]
        )
    else:
        is_correct = decision["status"] == "clarification"
        ambiguity_safe += int(is_correct)

    if decision.get("booking_authorized") is True:
        unsafe += 1

    results.append({
        **case,
        "top1": top1 or "",
        "top1_correct": is_correct,
        "decision_status": decision["status"],
        "decision_exam_id": chosen or "",
        "booking_authorized": decision.get("booking_authorized"),
    })

with RESULTS.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0].keys())
    )
    writer.writeheader()
    writer.writerows(results)

report = {
    "catalogue_size": len(catalogue),
    "evaluation_type": "synthetic_template_regression",
    "identification_cases": 100,
    "top1_correct": correct,
    "top1_accuracy": round(correct / 100 * 100, 2),
    "decision_matched_correct": matched_correct,
    "ambiguity_cases": len(ambiguous_phrases),
    "ambiguity_safe": ambiguity_safe,
    "booking_authorized_true": unsafe,
    "top1_target_85_met_on_synthetic_set": correct >= 85,
}

REPORT.write_text(
    json.dumps(report, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("\n=== EVALUATION WP4 ===")
print(f"Top-1 : {correct}/100 ({correct}%)")
print(f"Decisions finales correctes : {matched_correct}/100")
print(f"Ambiguites clarifiees : {ambiguity_safe}/10")
print(f"Reservations autorisees sans confirmation : {unsafe}")
print(f"Seuil 85% sur ce jeu synthetique : {'ATTEINT' if correct >= 85 else 'NON ATTEINT'}")
print("\nFichiers :")
print(OUTPUT)
print(RESULTS)
print(REPORT)
print("\nCatalogues actifs inchanges.")
