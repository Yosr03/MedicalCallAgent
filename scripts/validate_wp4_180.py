import csv
from pathlib import Path
from collections import Counter

import src.exam_matching.catalogue_cache as cc
import src.exam_matching.rules_cache as rc

from src.exam_matching.matcher import recognize_exam
from src.exam_matching.decision import decide_match

DATA = Path("data/exams")
CATALOGUE = DATA / "catalogue_examens_preview_180.csv"
RULES = DATA / "laterality_rules_preview_180.csv"
REPORT = DATA / "validation_wp4_180.txt"

# Redirection uniquement en memoire, pour ce processus.
cc.CATALOGUE_PATH = CATALOGUE.resolve()
rc.RULES_PATH = RULES.resolve()

cc.clear_catalogue_cache()
rc.clear_rules_cache()

with CATALOGUE.open(encoding="utf-8-sig", newline="") as f:
    exams = list(csv.DictReader(f))

with RULES.open(encoding="utf-8-sig", newline="") as f:
    rules = list(csv.DictReader(f))

assert len(exams) == 180
assert len(rules) == 180
assert {e["exam_id"] for e in exams} == {
    r["exam_id"] for r in rules
}

# Verifier que les deux caches utilisent les previews.
assert len(cc.get_catalogue()) == 180
assert len(rc.get_laterality_rules()) == 180

# Tests representatifs : examens deja reconnus.
cases = [
    ("Je veux une IRM du genou droit", "EX011"),
    ("Je voudrais une IRM du genou gauche", "EX012"),
    ("Je veux une radiographie du genou droit", "EX013"),
    ("Je souhaite une mammographie bilaterale", "EX010"),
]

results = []

for phrase, expected_id in cases:
    result = decide_match(phrase)
    exam = result.get("exam") or {}
    actual_id = exam.get("exam_id")

    success = (
        result["status"] == "matched"
        and actual_id == expected_id
        and result.get("booking_authorized") is False
    )

    results.append((phrase, expected_id, actual_id, success))

# Examiner chaque nouvel examen sans reserver.
status_counts = Counter()
problems = []

for exam in exams:
    result = recognize_exam(exam["exam_name"])
    status_counts[result["status"]] += 1

    candidate_ids = {
        c["exam_id"]
        for c in result.get("candidates", [])
    }

    if exam["exam_id"] not in candidate_ids:
        problems.append(
            f'{exam["exam_id"]} | {exam["exam_name"]} | '
            f'Absent des candidats'
        )

lines = [
    "=== VALIDATION WP4 - 180 EXAMENS ===",
    f"Catalogue charge : {len(exams)}",
    f"Regles chargees : {len(rules)}",
    "",
    "TESTS REPRESENTATIFS :",
]

for phrase, expected, actual, success in results:
    lines.append(
        f'{"OK" if success else "ECHEC"} | '
        f'{expected} | obtenu={actual} | {phrase}'
    )

lines.extend([
    "",
    "RECONNAISSANCE DES NOMS DU CATALOGUE :",
    f"Examens testes : {len(exams)}",
    f"Examens absents des candidats : {len(problems)}",
    "",
    "STATUTS :",
])

for status, count in sorted(status_counts.items()):
    lines.append(f"{status} : {count}")

lines.extend(["", "ANOMALIES :"])
lines.extend(problems if problems else ["Aucune absence detectee"])

REPORT.write_text("\n".join(lines), encoding="utf-8")

print("\n".join(lines))
print("\nRapport :", REPORT)
print("Fichiers actifs inchanges.")
