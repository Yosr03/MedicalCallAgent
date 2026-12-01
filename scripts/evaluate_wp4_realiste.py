from pathlib import Path
import csv
import json

import src.exam_matching.catalogue_cache as cc
import src.exam_matching.rules_cache as rc
from src.exam_matching.matcher import recognize_exam
from src.exam_matching.decision import decide_match

ROOT = Path("data/exams")
cc.CATALOGUE_PATH = (ROOT / "catalogue_examens_preview_180.csv").resolve()
rc.RULES_PATH = (ROOT / "laterality_rules_preview_180.csv").resolve()
cc.clear_catalogue_cache()
rc.clear_rules_cache()

catalogue = cc.get_catalogue()
assert len(catalogue) == 180

# Phrases redigees manuellement pour cette evaluation.
# Chaque ligne contient : examen attendu, phrase du patient.
identification = [
    ("EX011", "Le docteur veut regarder mon genou droit avec une IRM"),
    ("EX012", "Il me faut une IRM pour le genou gauche"),
    ("EX013", "Je dois faire une radio du genou du cote droit"),
    ("EX010", "Je voudrais une mammo des deux seins"),
    ("EX004", "On m'a demande un scanner des poumons"),
    ("EX006", "J'ai besoin d'une radio pour mes poumons"),
    ("EX009", "Je dois faire une echo de la thyroide"),
    ("EX108", "Mon medecin veut un scanner des arteres pulmonaires"),
    ("EX083", "Je dois faire une IRM de l'hypophyse"),
    ("EX115", "On m'a prescrit un scanner des voies urinaires"),
    ("EX125", "Je dois passer un scanner des coronaires"),
    ("EX081", "Je voudrais une echo du coeur"),
    ("EX001", "Je dois faire une IRM du genou, sans precision du cote"),
    ("EX012", "C'est pour mon genou gauche, une IRM"),
    ("EX011", "C'est mon genou droit qu'il faut examiner en IRM"),
    ("EX013", "Le medecin veut une radiographie de mon genou droit"),
    ("EX006", "Je voudrais faire une radiographie pulmonaire"),
    ("EX009", "C'est une echographie pour ma glande thyroide"),
    ("EX004", "Le pneumologue m'a prescrit un scanner thoracique"),
    ("EX010", "Je dois passer une mammographie des deux cotes"),
    ("EX011", "J'ai une prescription pour une IRM de mon genou droit"),
    ("EX012", "Est-ce que je peux reserver une IRM du genou gauche ?"),
    ("EX013", "J'ai mal au genou droit et le medecin demande une radio"),
    ("EX006", "Je cherche un rendez-vous pour une radio du thorax"),
    ("EX009", "C'est pour verifier ma thyroide avec une echographie"),
    ("EX004", "Il faut scanner mon thorax"),
    ("EX010", "Le radiologue m'a demande une mammo bilaterale"),
    ("EX083", "Mon ordonnance parle d'une IRM de la glande hypophysaire"),
    ("EX081", "Je dois faire une echographie cardiaque"),
    ("EX125", "Je cherche un rendez-vous pour un scanner coronaire"),
    ("EX115", "Je dois faire un examen scanner des voies urinaires"),
    ("EX108", "On doit examiner mes arteres pulmonaires au scanner"),
    ("EX011", "Je dois passer une IRM au niveau du genou droit"),
    ("EX012", "Le genou gauche est concerne par l'IRM"),
    ("EX013", "Je veux faire une radio du genou a droite"),
    ("EX006", "Une radiographie du thorax s'il vous plait"),
    ("EX009", "Une echo thyroidienne pour mon controle"),
    ("EX004", "Un scanner au niveau des poumons"),
    ("EX010", "Une mammographie pour les deux seins"),
    ("EX081", "Une echographie de mon coeur"),
    ("EX083", "Une IRM au niveau de l'hypophyse"),
    ("EX115", "Un scanner pour explorer les voies urinaires"),
    ("EX125", "Un scanner des arteres du coeur"),
    ("EX108", "Un angioscanner des poumons"),
    ("EX011", "IRM genou droit, c'est sur mon ordonnance"),
    ("EX012", "IRM genou gauche, je veux un rendez-vous"),
    ("EX013", "Radio genou droit, je voudrais une date"),
    ("EX006", "Radio thorax pour cette semaine"),
    ("EX009", "Echo thyroide, c'est pour un bilan"),
    ("EX004", "Scanner poumons, c'est assez urgent"),
    ("EX010", "Mammo des deux seins, j'ai une ordonnance"),
    ("EX081", "Echo cardiaque, je cherche un rendez-vous"),
    ("EX083", "IRM hypophyse, c'est ce que le docteur a ecrit"),
    ("EX115", "Scanner urinaire, j'ai une prescription"),
    ("EX125", "Scanner coronaires, pour un controle"),
    ("EX108", "Scanner arteres pulmonaires, pour un bilan"),
    ("EX011", "Mon docteur m'envoie faire une IRM du genou droit"),
    ("EX012", "Je dois verifier le genou gauche par IRM"),
    ("EX013", "Le genou droit doit etre radiographie"),
    ("EX006", "Mon medecin veut une radio de ma cage thoracique"),
    ("EX009", "On veut regarder ma thyroide par echographie"),
    ("EX004", "Je cherche un scanner pour examiner les poumons"),
    ("EX010", "J'ai une prescription de mammographie bilaterale"),
    ("EX081", "Le cardiologue m'a prescrit une echographie du coeur"),
    ("EX083", "Je cherche une IRM pour explorer l'hypophyse"),
    ("EX115", "Le docteur a demande un scanner des voies urinaires"),
    ("EX125", "Je cherche un scanner pour examiner les coronaires"),
    ("EX108", "Il faut verifier les arteres pulmonaires par scanner"),
    ("EX011", "C'est une IRM pour le genou de droite"),
    ("EX012", "C'est une IRM pour le genou de gauche"),
]

assert len(identification) == 70

# Les cas suivants doivent demander une clarification.
ambiguities = [
    "Je veux une IRM du genou",
    "Je veux une radio du genou",
    "Je dois faire une IRM mais je ne sais plus de quelle partie",
    "Je voudrais un scanner mais je ne sais pas lequel",
    "Mon medecin a prescrit un examen d'imagerie",
    "Je veux une IRM du genou droit ou gauche",
    "Je voudrais une radio ou un scanner du thorax",
    "Je veux une IRM du genou droit et une radio du thorax",
    "Je veux une IRM du genou droit et une IRM cerebrale",
    "Je veux une radio du thorax et une radio du genou droit",
    "Je veux une IRM du genou droit et une IRM du genou gauche",
    "Je veux une IRM du genou droit mais aussi une IRM du cerveau",
    "Je ne veux pas une IRM du genou droit",
    "Je crois que c'est une radio du genou droit",
    "Je ne sais pas si c'est une radio ou une IRM",
    "Je voulais une IRM du genou gauche finalement droit",
    "Je veux une radio du genou droit pas gauche",
    "Je veux une IRM du genou droit et gauche",
    "Je souhaite une mammographie mais je ne sais pas laquelle",
    "Je veux une radio du thorax et peut etre un scanner",
    "Je ne sais plus si c'est le genou droit ou gauche",
    "Le docteur m'a parle d'une IRM ou d'un scanner",
    "Je veux une echographie mais je ne sais pas ou",
    "Je voudrais une IRM du genou et du cerveau",
    "Je dois faire une radio du thorax et du genou",
    "Je veux une IRM du genou droit, ou peut etre gauche",
    "Le medecin a change la prescription du genou gauche au droit",
    "Je cherche un rendez-vous mais je n'ai pas mon ordonnance",
    "Je voudrais une IRM du genou droit et un autre examen",
    "Je ne connais pas le nom exact de mon examen",
]

assert len(ambiguities) == 30

cases = [
    {
        "type": "identification",
        "phrase": phrase,
        "expected_exam_id": exam_id,
        "expected_status": "matched",
    }
    for exam_id, phrase in identification
]

cases += [
    {
        "type": "ambiguity",
        "phrase": phrase,
        "expected_exam_id": "",
        "expected_status": "clarification",
    }
    for phrase in ambiguities
]

dataset_path = ROOT / "evaluation_wp4_realiste_100.csv"
results_path = ROOT / "resultats_wp4_realiste_100.csv"
report_path = ROOT / "rapport_wp4_realiste_100.json"

with dataset_path.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(cases[0].keys()))
    writer.writeheader()
    writer.writerows(cases)

results = []
top1_correct = 0
decision_correct = 0
ambiguity_correct = 0
unsafe = 0

for case in cases:
    recognition = recognize_exam(case["phrase"])
    candidates = recognition.get("candidates", [])
    top1 = candidates[0]["exam_id"] if candidates else ""

    decision = decide_match(case["phrase"])
    chosen = (decision.get("exam") or {}).get("exam_id", "")

    if case["type"] == "identification":
        top1_ok = top1 == case["expected_exam_id"]
        decision_ok = (
            decision.get("status") == "matched"
            and chosen == case["expected_exam_id"]
        )
        top1_correct += int(top1_ok)
        decision_correct += int(decision_ok)
    else:
        top1_ok = None
        decision_ok = decision.get("status") == "clarification"
        ambiguity_correct += int(decision_ok)

    unsafe += int(decision.get("booking_authorized") is True)

    results.append({
        **case,
        "top1": top1,
        "top1_correct": top1_ok,
        "decision_status": decision.get("status", ""),
        "decision_exam_id": chosen,
        "decision_correct": decision_ok,
        "booking_authorized": decision.get("booking_authorized"),
    })

with results_path.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
    writer.writeheader()
    writer.writerows(results)

report = {
    "evaluation_type": "manually_authored_synthetic_phrases",
    "catalogue_size": len(catalogue),
    "identification_cases": 70,
    "top1_correct": top1_correct,
    "top1_accuracy": round(top1_correct / 70 * 100, 2),
    "decision_correct": decision_correct,
    "decision_accuracy": round(decision_correct / 70 * 100, 2),
    "ambiguity_cases": 30,
    "ambiguity_correct": ambiguity_correct,
    "ambiguity_accuracy": round(ambiguity_correct / 30 * 100, 2),
    "booking_authorized_without_confirmation": unsafe,
    "top1_target_85_met": top1_correct / 70 >= 0.85,
}

report_path.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("\n=== EVALUATION REALISTE WP4 ===")
print(f"Top-1 : {top1_correct}/70 ({report['top1_accuracy']}%)")
print(f"Decisions finales : {decision_correct}/70 ({report['decision_accuracy']}%)")
print(f"Clarifications : {ambiguity_correct}/30 ({report['ambiguity_accuracy']}%)")
print(f"Reservations autorisees sans confirmation : {unsafe}")
print(f"Objectif Top-1 >= 85% : {'ATTEINT' if report['top1_target_85_met'] else 'NON ATTEINT'}")

print("\n=== ERREURS D'IDENTIFICATION ===")
for row in results:
    if row["type"] == "identification" and not row["top1_correct"]:
        print(
            f"Attendu={row['expected_exam_id']} | "
            f"Obtenu={row['top1'] or 'AUCUN'} | "
            f"{row['phrase']}"
        )

print("\n=== CLARIFICATIONS MANQUEES ===")
for row in results:
    if row["type"] == "ambiguity" and not row["decision_correct"]:
        print(
            f"Statut={row['decision_status']} | "
            f"{row['phrase']}"
        )

print("\nFichiers generes :")
print(dataset_path)
print(results_path)
print(report_path)
print("\nCatalogues actifs inchanges.")
