from pathlib import Path

import src.exam_matching.catalogue_cache as cc
import src.exam_matching.rules_cache as rc
from src.exam_matching.decision import decide_match

cc.CATALOGUE_PATH = Path(
    "data/exams/catalogue_examens_preview_180.csv"
).resolve()

rc.RULES_PATH = Path(
    "data/exams/laterality_rules_preview_180.csv"
).resolve()

cc.clear_catalogue_cache()
rc.clear_rules_cache()

phrases = [
    "Je veux une IRM du genou droit et une IRM cerebrale",
    "Je veux une radio du thorax et une radio du genou droit",
    "Je veux une IRM du genou droit et une IRM du genou gauche",
    "Je ne veux pas une IRM du genou droit, je veux une radio du thorax",
    "Je veux une IRM du genou droit, mais aussi une IRM du cerveau",
]

print("\n=== TEST SECURITE MULTI-EXAMENS ===")

for phrase in phrases:
    result = decide_match(phrase)
    status = result.get("status")
    ok = status == "clarification"

    print(
        ("OK" if ok else "ECHEC"),
        "|", status,
        "|", phrase
    )
