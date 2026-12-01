
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.exam_matching.matcher import recognize_exam

phrases = [
    "Je voudrais une IRM du genou",
    "Je voudrais une IRM",
    "Je veux un scanner du genou",
    "Je veux une radio des poumons",
    "Je souhaite une échographie",
    "Je voudrais une IRM du genou droit",
    "Je veux une IRM du genou et du cerveau",
]

for phrase in phrases:
    result = recognize_exam(phrase)

    print("\n" + "=" * 55)
    print("PATIENT :", phrase)
    print("STATUT :", result["status"])
    print("RAISON :", result.get("reason", "Aucune"))
    print("CANDIDATS :")

    for exam in result["candidates"]:
        print(
            exam["exam_id"],
            "-",
            exam["exam_name"],
            "- Score :",
            exam["score"]
        )
