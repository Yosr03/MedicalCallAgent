
from pathlib import Path

import pandas as pd

from functools import lru_cache

ROOT = Path(__file__).resolve().parents[2]

CONFUSABLE_PATH = (
    ROOT / "data/exams/confusable_pairs.csv"
)


@lru_cache(maxsize=1)
def load_confusable_pairs():
    return pd.read_csv(
        CONFUSABLE_PATH,
        encoding="utf-8-sig"
    )


def clear_confusable_cache():
    load_confusable_pairs.cache_clear()


def find_confusable_exams(exam_id):
    """
    Retourne les examens connus comme confusables
    avec l'examen fourni.
    """
    pairs = load_confusable_pairs()
    results = []

    for _, row in pairs.iterrows():
        if row["exam_id_1"] == exam_id:
            results.append({
                "exam_id": row["exam_id_2"],
                "reason": row["reason"]
            })

        elif row["exam_id_2"] == exam_id:
            results.append({
                "exam_id": row["exam_id_1"],
                "reason": row["reason"]
            })

    return results


def check_candidate_confusion(candidate_ids):
    """
    Identifie les paires confusables présentes
    simultanément parmi les candidats.

    Ne prend aucune décision de réservation.
    """
    pairs = load_confusable_pairs()
    candidate_ids = set(candidate_ids)
    conflicts = []

    for _, row in pairs.iterrows():
        first = row["exam_id_1"]
        second = row["exam_id_2"]

        if first in candidate_ids and second in candidate_ids:
            conflicts.append({
                "exam_id_1": first,
                "exam_id_2": second,
                "reason": row["reason"]
            })

    return conflicts
