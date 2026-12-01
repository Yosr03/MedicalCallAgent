
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.exam_matching.matcher import recognize_exam
from src.exam_matching.decision import decide_match

phrases = [
    "Je souhaite une mammo",
    "Je souhaite une mammographie bilatérale",
    "Je souhaite une mammographie du sein gauche",
    "Je souhaite une mammographie du sein droit",
]

for phrase in phrases:
    recognition = recognize_exam(phrase)
    decision = decide_match(phrase)

    print("\n" + "=" * 55)
    print("PATIENT :", phrase)
    print("RECONNAISSANCE :", recognition)
    print("DECISION :", decision)
