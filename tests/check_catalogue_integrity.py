
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "exams"

catalogue = pd.read_csv(
    DATA / "catalogue_examens.csv",
    encoding="utf-8-sig"
)

rules = pd.read_csv(
    DATA / "laterality_rules.csv",
    encoding="utf-8-sig"
)

pairs = pd.read_csv(
    DATA / "confusable_pairs.csv",
    encoding="utf-8-sig"
)

print("\n===== INTEGRITE DU CATALOGUE =====")

exam_ids = set(catalogue["exam_id"])

print("Examens :", len(catalogue))
print("Regles de lateralite :", len(rules))
print("Paires confusables :", len(pairs))

assert catalogue["exam_id"].is_unique, (
    "Identifiants d'examens dupliques"
)

assert rules["exam_id"].is_unique, (
    "Regles de lateralite dupliquees"
)

assert set(rules["exam_id"]) == exam_ids, (
    "Regles de lateralite manquantes ou inconnues"
)

assert pairs["exam_id_1"].isin(exam_ids).all(), (
    "Paire confusable : premier identifiant inconnu"
)

assert pairs["exam_id_2"].isin(exam_ids).all(), (
    "Paire confusable : deuxieme identifiant inconnu"
)

assert (
    pairs["exam_id_1"] != pairs["exam_id_2"]
).all(), (
    "Un examen est confondu avec lui-meme"
)

print("\nToutes les verifications ont reussi.")
