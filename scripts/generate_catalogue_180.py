
import csv
from pathlib import Path

from src.exam_matching.matcher import MODALITIES, REGIONS

DATA_DIR = Path("data/exams")
SOURCE = DATA_DIR / "catalogue_examens.csv"
OUTPUT = DATA_DIR / "catalogue_examens_preview_55.csv"

new_exams = [
    ("IRM", "Main", "À préciser"),
    ("IRM", "Pied", "À préciser"),
    ("IRM", "Cou", "Non applicable"),
    ("IRM", "Utérus", "Non applicable"),
    ("IRM", "Cœur", "Non applicable"),
    ("Scanner", "Main", "À préciser"),
    ("Scanner", "Pied", "À préciser"),
    ("Scanner", "Cou", "Non applicable"),
    ("Scanner", "Reins", "Non applicable"),
    ("Scanner", "Colonne lombaire", "Non applicable"),
    ("Radio", "Main", "À préciser"),
    ("Radio", "Pied", "À préciser"),
    ("Radio", "Hanche", "À préciser"),
    ("Radio", "Bassin", "Non applicable"),
    ("Radio", "Colonne cervicale", "Non applicable"),
    ("Échographie", "Utérus", "Non applicable"),
    ("Échographie", "Ovaires", "Non applicable"),
    ("Échographie", "Cou", "Non applicable"),
    ("Échographie", "Poignet", "À préciser"),
    ("Échographie", "Hanche", "À préciser"),
]

with SOURCE.open(encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    columns = reader.fieldnames
    original = list(reader)

assert len(original) == 35
assert len(new_exams) == 20

existing_pairs = {
    (exam["modality"], exam["region"], exam["laterality"])
    for exam in original
}

new_rows = []

for index, (modality, region, laterality) in enumerate(
    new_exams, start=36
):
    assert modality in MODALITIES
    assert region in REGIONS
    assert (modality, region, laterality) not in existing_pairs

    exam_id = f"EX{index:03d}"

    new_rows.append({
        "exam_id": exam_id,
        "exam_name": f"{modality} - {region}",
        "modality": modality,
        "region": region,
        "laterality": laterality,
        "keywords": f"{modality.lower()} {region.lower()}",
        "available": "True",
    })

all_rows = original + new_rows

assert len(all_rows) == 55
assert len({row["exam_id"] for row in all_rows}) == 55

with OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=columns)
    writer.writeheader()
    writer.writerows(all_rows)

print("Catalogue de prévisualisation créé :", OUTPUT)
print("Examens conservés :", len(original))
print("Examens ajoutés :", len(new_rows))
print("Total :", len(all_rows))
print("Catalogue principal inchangé.")
