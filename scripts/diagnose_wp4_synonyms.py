from src.exam_matching.matcher import (
    detect_modality,
    detect_region,
    detect_laterality,
    recognize_exam,
)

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

print("\n=== DIAGNOSTIC DES SYNONYMES ===")

for phrase in phrases:
    result = recognize_exam(phrase)

    print("\n" + "=" * 60)
    print("Phrase :", phrase)
    print("Modalites :", detect_modality(phrase))
    print("Regions :", detect_region(phrase))
    print("Lateralites :", detect_laterality(phrase))
    print("Statut :", result.get("status"))
    print("Raison :", result.get("reason"))

    candidates = result.get("candidates", [])

    for candidate in candidates[:5]:
        print(
            candidate["exam_id"],
            "|",
            candidate["exam_name"],
            "| score :",
            candidate["score"],
        )
