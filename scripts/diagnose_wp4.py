from pathlib import Path
import inspect

import src.exam_matching.catalogue_cache as cc
import src.exam_matching.rules_cache as rc
import src.exam_matching.matcher as matcher

cc.CATALOGUE_PATH = Path(
    "data/exams/catalogue_examens_preview_180.csv"
).resolve()

rc.RULES_PATH = Path(
    "data/exams/laterality_rules_preview_180.csv"
).resolve()

cc.clear_catalogue_cache()
rc.clear_rules_cache()

cases = [
    ("Je veux une IRM du genou droit", "EX011"),
    ("Je voudrais une IRM du genou gauche", "EX012"),
    ("Je veux une radiographie du genou droit", "EX013"),
    ("Je dois passer un angioscanner pulmonaire", "EX108"),
    ("Je dois passer un uroscanner", "EX115"),
]

print("\n=== DIAGNOSTIC WP4 ===")

for phrase, expected in cases:
    result = matcher.recognize_exam(phrase)

    print("\nPHRASE :", phrase)
    print("ATTENDU :", expected)
    print("STATUT :", result["status"])
    print("RAISON :", result.get("reason"))
    print("MODALITES :", matcher.detect_modality(phrase))
    print("REGIONS :", matcher.detect_region(phrase))
    print("LATERALITES :", matcher.detect_laterality(phrase))

    candidates = result.get("candidates", [])

    print("TOP 5 :")
    for candidate in candidates[:5]:
        print(
            candidate["exam_id"],
            candidate["exam_name"],
            candidate["score"]
        )

    print(
        "EXAMEN ATTENDU PRESENT :",
        expected in [c["exam_id"] for c in candidates]
    )

print("\n=== VERIFICATION DES FONCTIONS ===")

for name in [
    "exact_catalogue_match",
    "find_explicit_exam_in_phrase",
]:
    function = getattr(matcher, name, None)

    if function is None:
        print(name, ": ABSENTE")
    else:
        print("\n", name, ":")
        source = inspect.getsource(function)
        for line in source.splitlines():
            if "pattern =" in line or "re.search" in line:
                print(repr(line))

print("\nDiagnostic termine. Aucun fichier modifie.")
