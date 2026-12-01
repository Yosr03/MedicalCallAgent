
import csv
from pathlib import Path

from src.exam_matching.matcher import MODALITIES, REGIONS

DATA = Path("data/exams")
SOURCE = DATA / "catalogue_examens_preview_55.csv"
OUTPUT = DATA / "catalogue_examens_preview_180.csv"

# Examens proposés pour enrichir le catalogue.
# Les protocoles et la pertinence médicale seront
# validés avant toute activation.
new_exams = [
    ("IRM", "Thorax", "IRM thoracique"),
    ("IRM", "Abdomen", "IRM abdominale"),
    ("IRM", "Seins", "IRM mammaire"),
    ("IRM", "Reins", "IRM rénale"),
    ("IRM", "Prostate", "IRM prostatique"),
    ("IRM", "Ovaires", "IRM ovarienne"),
    ("IRM", "Sinus", "IRM des sinus"),
    ("IRM", "Vaisseaux", "Angio-IRM"),

    ("Scanner", "Genou", "Scanner du genou"),
    ("Scanner", "Épaule", "Scanner de l'épaule"),
    ("Scanner", "Coude", "Scanner du coude"),
    ("Scanner", "Poignet", "Scanner du poignet"),
    ("Scanner", "Hanche", "Scanner de la hanche"),
    ("Scanner", "Cheville", "Scanner de la cheville"),
    ("Scanner", "Colonne dorsale", "Scanner dorsal"),

    ("Radio", "Colonne lombaire", "Radiographie lombaire"),
    ("Radio", "Colonne dorsale", "Radiographie dorsale"),
    ("Radio", "Abdomen", "Radiographie abdominale"),
    ("Radio", "Sinus", "Radiographie des sinus"),

    ("Échographie", "Seins", "Échographie mammaire"),
    ("Échographie", "Genou", "Échographie du genou"),
    ("Échographie", "Coude", "Échographie du coude"),
    ("Échographie", "Main", "Échographie de la main"),
    ("Échographie", "Cheville", "Échographie de la cheville"),
    ("Échographie", "Pied", "Échographie du pied"),
    ("Échographie", "Cœur", "Échocardiographie"),
    ("Échographie", "Vaisseaux", "Échographie vasculaire"),
]

with SOURCE.open(encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    columns = reader.fieldnames
    existing = list(reader)

assert len(existing) == 55

existing_names = {
    e["exam_name"].casefold().strip()
    for e in existing
}

rows = []

for index, (modality, region, name) in enumerate(
    new_exams, start=56
):
    assert modality in MODALITIES
    assert region in REGIONS
    assert name.casefold().strip() not in existing_names

    rows.append({
        "exam_id": f"EX{index:03d}",
        "exam_name": name,
        "modality": modality,
        "region": region,
        "laterality": "Non applicable",
        "keywords": name.lower(),
        "available": "False",
    })

preview = existing + rows

with OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=columns)
    writer.writeheader()
    writer.writerows(preview)

print("=== PREVISUALISATION ===")
print("Examens existants :", len(existing))
print("Nouveaux examens :", len(rows))
print("Total :", len(preview))
print("Fichier :", OUTPUT)
print("Fichiers principaux inchanges.")
