from pathlib import Path

import src.exam_matching.catalogue_cache as cc
import src.exam_matching.rules_cache as rc

from src.exam_matching.matcher import (
    detect_modality,
    detect_region,
    detect_laterality,
    recognize_exam,
)

root = Path("data/exams")

cc.CATALOGUE_PATH = (
    root / "catalogue_examens_preview_180.csv"
).resolve()

rc.RULES_PATH = (
    root / "laterality_rules_preview_180.csv"
).resolve()

cc.clear_catalogue_cache()
rc.clear_rules_cache()

phrases = [
    "Scanner des arteres pulmonaires",
    "Scanner des voies urinaires",
    "Scanner des coronaires",
    "Radiographie pulmonaire",
    "Mammo des deux seins",
    "Angioscanner des poumons",
    "Scanner coronaire",
    "Echo du coeur",
]

print("\n=== DIAGNOSTIC CATALOGUE 180 ===")

for phrase in phrases:
    result = recognize_exam(phrase)

    print("\n" + "=" * 60)
    print("Phrase :", phrase)
    print("Modalites :", detect_modality(phrase))
    print("Regions :", detect_region(phrase))
    print("Lateralites :", detect_laterality(phrase))
    print("Statut :", result.get("status"))
    print("Raison :", result.get("reason"))

    for candidate in result.get("candidates", [])[:5]:
        print(
            candidate["exam_id"],
            "|",
            candidate["exam_name"],
            "|",
            candidate["score"],
        )

print("\nCatalogue utilise :", cc.CATALOGUE_PATH)
print("Regles utilisees :", rc.RULES_PATH)
