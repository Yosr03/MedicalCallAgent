
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.exam_matching.matcher import recognize_exam

test_cases = [
    ("Je dois faire une radio des poumons", "EX006"),
    ("Mon médecin m'a prescrit une IRM de la tête", "EX002"),
    ("Je voudrais une écho du ventre", "EX008"),
    ("Je dois passer un scanner abdominal", "EX005"),
    ("Je voudrais une radio du genou", "EX007"),
    ("Je dois faire une IRM du bas du dos", "EX003"),
    ("Je souhaite une mammo", "EX010"),
]

success = 0

for phrase, expected in test_cases:
    result = recognize_exam(phrase)
    candidates = result.get("candidates", [])

    predicted = (
        candidates[0]["exam_id"]
        if candidates else None
    )

    correct = predicted == expected

    if correct:
        success += 1

    print("\nPatient :", phrase)
    print("Attendu :", expected)
    print("Prédit :", predicted)
    print("Résultat :", "OK" if correct else "ERREUR")

print("\n" + "=" * 50)
print(f"Résultats : {success}/{len(test_cases)}")
