
from src.exam_matching.decision import decide_match

phrases = [
    "Je ne veux pas une IRM du genou droit",
    "Je veux une IRM du genou droit ou gauche",
    "Je crois que c'est une radio du genou droit",
    "Je veux une IRM du genou droit et une radio du thorax",
    "Je voulais une IRM du genou gauche, finalement droit",
    "Je souhaite une mammographie, mais je ne sais pas laquelle",
    "Je veux une radio du genou droit, pas gauche",
]

for phrase in phrases:
    result = decide_match(phrase)

    print("\n" + "=" * 65)
    print("PATIENT :", phrase)
    print("STATUT :", result["status"])
    print("RAISON :", result.get("reason"))
    print("EXAMEN :", result.get("exam"))
    print("RÉSERVATION :", result.get("booking_authorized"))
