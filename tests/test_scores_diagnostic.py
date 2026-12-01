
from src.exam_matching.matcher import recognize_exam
from src.exam_matching.decision import decide_match

phrases = [
    "Je veux une IRM du genou droit",
    "Je souhaite une radiographie du genou gauche",
    "Je voudrais un scanner thoracique",
    "Je veux une échographie de la thyroïde",
    "Je veux une IRM du genou droit bizarre",
    "Je souhaite une radio du genou droit, je ne connais pas le nom exact",
    "Je voudrais une IRM du genou pour un examen inconnu",
]

for phrase in phrases:
    recognition = recognize_exam(phrase)
    decision = decide_match(phrase)

    print("\n" + "=" * 65)
    print("PATIENT :", phrase)
    print("DÉCISION :", decision["status"])
    print("RAISON :", decision.get("reason"))
    print("CANDIDATS :")

    for candidate in recognition.get("candidates", [])[:5]:
        print(
            candidate["exam_id"],
            "|",
            candidate["exam_name"],
            "| score :",
            candidate["score"]
        )
