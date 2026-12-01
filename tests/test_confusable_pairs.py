
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

catalogue = pd.read_csv(
    ROOT / "data/exams/catalogue_examens.csv"
)

pairs = pd.read_csv(
    ROOT / "data/exams/confusable_pairs.csv"
)

exam_ids = set(catalogue["exam_id"])

for _, pair in pairs.iterrows():
    exam_1 = pair["exam_id_1"]
    exam_2 = pair["exam_id_2"]

    assert exam_1 in exam_ids, f"Examen inconnu : {exam_1}"
    assert exam_2 in exam_ids, f"Examen inconnu : {exam_2}"
    assert exam_1 != exam_2, "Paire invalide"

    print(f"OK : {exam_1} / {exam_2}")

print("\nToutes les paires sont valides.")
