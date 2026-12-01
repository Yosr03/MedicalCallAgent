
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.exam_matching.decision import decide_match

test_cases = [
    ("Je veux une IRM du genou droit et gauche", "clarification"),
    ("Je veux une IRM du cerveau droit", "clarification"),
    ("Je veux un scanner du thorax gauche", "clarification"),
    ("Je veux une radio du genou gauche", "matched"),
]

for phrase, expected in test_cases:
    result = decide_match(phrase)

    status = result["status"]
    verdict = "OK" if status == expected else "ERREUR"

    print("\n" + "=" * 55)
    print("Patient :", phrase)
    print("Statut obtenu :", status)
    print("Statut attendu :", expected)
    print("Raison :", result.get("reason", "Aucune"))
    print("Résultat :", verdict)
