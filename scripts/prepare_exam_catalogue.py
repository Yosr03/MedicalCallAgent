
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "exams"

CATALOGUE_PATH = DATA_DIR / "catalogue_examens.csv"
BACKUP_PATH = DATA_DIR / "catalogue_examens_backup_15.csv"

TARGET_COUNT = 180

EXPECTED_COLUMNS = [
    "exam_id",
    "exam_name",
    "modality",
    "region",
    "laterality",
    "keywords",
    "available",
]


def main():
    original = pd.read_csv(
        BACKUP_PATH,
        encoding="utf-8-sig"
    )

    assert len(original) == 15, (
        "La sauvegarde doit contenir 15 examens"
    )

    assert original.columns.tolist() == EXPECTED_COLUMNS, (
        "Structure du catalogue incorrecte"
    )

    assert original["exam_id"].is_unique, (
        "Identifiants dupliques"
    )

    assert original["exam_id"].notna().all(), (
        "Identifiants manquants"
    )

    assert original["exam_name"].notna().all(), (
        "Noms d'examens manquants"
    )

    print("\n===== PREPARATION DU CATALOGUE =====")
    print("Examens existants :", len(original))
    print("Objectif :", TARGET_COUNT)
    print(
        "Examens a ajouter :",
        TARGET_COUNT - len(original)
    )

    print("\nRepartition actuelle :")
    print(original["modality"].value_counts())

    print("\nSauvegarde validee.")
    print("Aucun fichier du catalogue n'a ete modifie.")


if __name__ == "__main__":
    main()
