
from src.exam_matching.matcher import recognize_exam
from src.exam_matching.decision import decide_match

phrases = [
    "Je veux une IRM du genou droit",
    "Je veux une IRM du genou gauche",
    "Je veux une IRM du genou",
    "Je veux une radio du genou droit",
    "Je veux une radio du genou gauche",
    "Je souhaite une mammographie du sein gauche",
    "Je souhaite une mammographie bilatérale",
]

for phrase in phrases:
    print("\n" + "=" * 60)
    print("PATIENT :", phrase)

    recognition = recognize_exam(phrase)
    decision = decide_match(phrase)

    print("RECONNAISSANCE :", recognition)
    print("DECISION :", decision["status"])
    print("RAISON :", decision.get("reason"))
    print("RESERVATION AUTORISEE :",
          decision.get("booking_authorized"))
