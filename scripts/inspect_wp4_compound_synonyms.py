from pathlib import Path
import pandas as pd

from src.exam_matching.matcher import normalize

path = Path(
    "data/exams/catalogue_examens_preview_180.csv"
)

df = pd.read_csv(path, encoding="utf-8-sig")
exam_map = df.set_index("exam_id")

synonyms = {
    "EX108": [
        "scanner des arteres pulmonaires",
        "scanner arteres pulmonaires",
        "arteres pulmonaires au scanner",
        "angioscanner des poumons",
    ],
    "EX115": [
        "scanner des voies urinaires",
        "scanner urinaire",
        "scanner pour explorer les voies urinaires",
    ],
}

print("\n=== VERIFICATION DES SYNONYMES ===")

for exam_id, expressions in synonyms.items():
    if exam_id not in exam_map.index:
        print("EXAMEN ABSENT :", exam_id)
        continue

    exam = exam_map.loc[exam_id]

    print("\nExamen :", exam_id)
    print("Nom :", exam["exam_name"])
    print("Modalite :", exam["modality"])
    print("Region :", exam["region"])
    print("Disponible :", exam["available"])

    for expression in expressions:
        print("  -", normalize(expression))

print("\n=== EXAMENS POTENTIELLEMENT PROCHES ===")

for region in ["Thorax", "Reins", "Vaisseaux", "Vessie"]:
    subset = df[
        (df["modality"] == "Scanner")
        & (df["region"] == region)
    ]

    print("\nRegion :", region)

    for _, row in subset.iterrows():
        print(row["exam_id"], "|", row["exam_name"])

print("\nAucun fichier modifie.")
