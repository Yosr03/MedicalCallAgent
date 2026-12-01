from pathlib import Path
import csv
import re

from src.exam_matching.matcher import normalize

root = Path("data/exams")

patterns = {
    "EX108": [
        r"\bscanner\b.*\barteres? pulmonaires?\b",
        r"\barteres? pulmonaires?\b.*\bscanner\b",
        r"\bangioscanner\b.*\bpoumons?\b",
    ],
    "EX115": [
        r"\bscanner\b.*\bvoies? urinaires?\b",
        r"\bscanner\b.*\burinaire\b",
    ],
}

with (
    root / "evaluation_wp4_realiste_100.csv"
).open(encoding="utf-8-sig", newline="") as f:
    cases = list(csv.DictReader(f))

with (
    root / "resultats_wp4_realiste_100.csv"
).open(encoding="utf-8-sig", newline="") as f:
    results = list(csv.DictReader(f))

print("\n=== COLONNES DES RESULTATS ===")
print(list(results[0].keys()))

print("\n=== SIMULATION DES SYNONYMES ===")

matches = []

for case in cases:
    if case["type"] != "identification":
        continue

    phrase = normalize(case["phrase"])
    detected = []

    for exam_id, expressions in patterns.items():
        if any(re.search(p, phrase) for p in expressions):
            detected.append(exam_id)

    if detected:
        matches.append({
            "phrase": case["phrase"],
            "expected": case["expected_exam_id"],
            "detected": "|".join(detected),
        })

for match in matches:
    print(
        match["expected"],
        "->",
        match["detected"],
        "|",
        match["phrase"],
    )

correct = sum(
    m["expected"] == m["detected"]
    for m in matches
)

print("\nCorrespondances :", len(matches))
print("Correspondances conformes aux annotations :", correct)
print("Aucun fichier modifie.")
