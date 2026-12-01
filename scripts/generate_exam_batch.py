
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "exams"

BACKUP = DATA_DIR / "catalogue_examens_backup_15.csv"
OUTPUT = DATA_DIR / "catalogue_examens_preview_35.csv"

original = pd.read_csv(BACKUP, encoding="utf-8-sig")

new_exams = [
    ("IRM", "Épaule"),
    ("IRM", "Coude"),
    ("IRM", "Poignet"),
    ("IRM", "Hanche"),
    ("IRM", "Cheville"),
    ("IRM", "Bassin"),
    ("IRM", "Colonne cervicale"),
    ("IRM", "Colonne dorsale"),
    ("Scanner", "Cerveau"),
    ("Scanner", "Bassin"),
    ("Scanner", "Sinus"),
    ("Scanner", "Colonne cervicale"),
    ("Radio", "Épaule"),
    ("Radio", "Coude"),
    ("Radio", "Poignet"),
    ("Radio", "Cheville"),
    ("Échographie", "Épaule"),
    ("Échographie", "Reins"),
    ("Échographie", "Vessie"),
    ("Échographie", "Prostate"),
]

rows = []

for index, (modality, region) in enumerate(new_exams, start=16):
    exam_id = f"EX{index:03d}"
    exam_name = f"{modality} - {region}"

    rows.append({
        "exam_id": exam_id,
        "exam_name": exam_name,
        "modality": modality,
        "region": region,
        "laterality": "À préciser",
        "keywords": f"{modality.lower()} {region.lower()}",
        "available": True,
    })

new_df = pd.DataFrame(rows, columns=original.columns)

preview = pd.concat(
    [original, new_df],
    ignore_index=True
)

assert len(preview) == 35
assert preview["exam_id"].is_unique

preview.to_csv(
    OUTPUT,
    index=False,
    encoding="utf-8-sig"
)

print("\n===== GENERATION DU PREMIER LOT =====")
print("Examens existants :", len(original))
print("Nouveaux examens :", len(new_df))
print("Total :", len(preview))
print("Fichier :", OUTPUT)
print("\nAucun fichier principal n'a ete modifie.")
