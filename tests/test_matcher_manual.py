
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.exam_matching.matcher import recognize_exam

test_cases = [
    ("Je voudrais une IRM du genou", "EX001"),
    ("Je veux un scanner des poumons", "EX004"),
    ("Je souhaite une radio du thorax", "EX006"),
    ("Je voudrais une échographie de la thyroïde", "EX009"),
    ("Je veux une IRM du cerveau", "EX002"),
    ("Je veux un examen du genou", None),
    ("Je voudrais une IRM ou un scanner", None),
]

for phrase, expected in test_cases:
    result = recognize_exam(phrase)
    candidates = result["candidates"]

    top_id = candidates[0]["exam_id"] if candidates else None

    if expected is None:
        verdict = "A CLARIFIER"
    else:
        verdict = "OK" if top_id == expected else "ERREUR"

    print(f"\nPatient : {phrase}")
    print(f"Modalité : {result.get('modality')}")
    print(f"Premier candidat : {top_id}")
    print(f"Attendu : {expected}")
    print(f"Résultat : {verdict}")
