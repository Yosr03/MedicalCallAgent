from pathlib import Path
import pandas as pd
import inspect

from src.exam_matching import decision
from src.exam_matching import laterality_filter

root = Path("data/exams")

catalogue = pd.read_csv(
    root / "catalogue_examens_preview_180.csv",
    encoding="utf-8-sig"
)

rules = pd.read_csv(
    root / "laterality_rules_preview_180.csv",
    encoding="utf-8-sig"
)

ids = [
    "EX001", "EX004", "EX006", "EX009",
    "EX010", "EX011", "EX012", "EX013",
    "EX081", "EX083", "EX108", "EX115",
    "EX125", "EX126", "EX170"
]

print("\n=== COLONNES DES REGLES ===")
print(rules.columns.tolist())

print("\n=== REGLES DE LATERALITE ===")
print(
    rules[rules["exam_id"].isin(ids)].to_string(index=False)
)

print("\n=== CATALOGUE ===")
print(
    catalogue[catalogue["exam_id"].isin(ids)][
        ["exam_id", "exam_name", "region", "laterality", "keywords"]
    ].to_string(index=False)
)

print("\n=== CODE DE DECISION ===")
print(inspect.getsource(decision.decide_match))

print("\n=== CODE DU FILTRE DE LATERALITE ===")
print(inspect.getsource(laterality_filter))
