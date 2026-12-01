
from functools import lru_cache
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

RULES_PATH = ROOT / "data/exams/laterality_rules.csv"


@lru_cache(maxsize=1)
def load_laterality_rules():
    return pd.read_csv(
        RULES_PATH,
        encoding="utf-8-sig"
    )


def get_laterality_rules():
    return load_laterality_rules().copy()


def clear_rules_cache():
    load_laterality_rules.cache_clear()
