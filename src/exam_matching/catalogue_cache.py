
from functools import lru_cache
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

CATALOGUE_PATH = (
    ROOT / "data/exams/catalogue_examens.csv"
)


@lru_cache(maxsize=1)
def load_catalogue():
    """
    Charge le catalogue une seule fois par processus.
    """
    return pd.read_csv(
        CATALOGUE_PATH,
        encoding="utf-8-sig"
    )


def get_catalogue():
    """
    Retourne une copie pour éviter qu'un appel
    modifie le catalogue conservé en mémoire.
    """
    return load_catalogue().copy()


def clear_catalogue_cache():
    """
    Recharge les données au prochain appel.
    À utiliser après une modification du CSV.
    """
    load_catalogue.cache_clear()
