
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "exams"

CATALOGUE_PATH = (
    DATA_DIR / "catalogue_examens_preview_35_corrected.csv"
)

RULES_PATH = DATA_DIR / "laterality_rules.csv"

OUTPUT_PATH = (
    DATA_DIR / "laterality_rules_preview_35.csv"
)

catalogue = pd.read_csv(
    CATALOGUE_PATH,
    encoding="utf-8-sig"
)

existing_rules = pd.read_csv(
    RULES_PATH,
    encoding="utf-8-sig"
)

existing_ids = set(existing_rules["exam_id"])

new_rules = []

for _, exam in catalogue.iterrows():

    exam_id = exam["exam_id"]

    if exam_id in existing_ids:
        continue

    laterality = exam["laterality"]

    if laterality == "À préciser":
        required = True
        allowed = "Droite|Gauche"

    elif laterality == "Non applicable":
        required = False
        allowed = "Non applicable"

    else:
        raise ValueError(
            f"Latéralité inconnue : {exam_id}"
        )

    new_rules.append({
        "exam_id": exam_id,
        "laterality_required": required,
        "allowed_lateralities": allowed,
    })

new_df = pd.DataFrame(
    new_rules,
    columns=existing_rules.columns
)

all_rules = pd.concat(
    [existing_rules, new_df],
    ignore_index=True
)

assert len(catalogue) == 35
assert len(existing_rules) == 15
assert len(new_df) == 20
assert len(all_rules) == 35

assert all_rules["exam_id"].is_unique

assert set(all_rules["exam_id"]) == set(
    catalogue["exam_id"]
)

all_rules.to_csv(
    OUTPUT_PATH,
    index=False,
    encoding="utf-8-sig"
)

print("\n===== REGLES DE LATERALITE =====")
print("Règles existantes :", len(existing_rules))
print("Nouvelles règles :", len(new_df))
print("Total :", len(all_rules))

print("\nNouvelles règles :")
print(new_df.to_string(index=False))

print("\nFichier généré :", OUTPUT_PATH)
print("Fichier principal inchangé.")
