import hashlib
import time

from pathlib import Path

from src.multilingual.arabizi_medical_normalizer import (
    ArabiziMedicalNormalizer
)

from src.ivr.safe_multi_intent_classifier import (
    SafeMultiIntentClassifier
)


protected_paths = [

    Path("data/annotations/arabizi_english_pairs_pilot.csv"),
    Path("src/multilingual/arabizi_translator.py"),
    Path("src/multilingual/safe_arabizi_translator.py"),
    Path("src/multilingual/arabizi_safety.py"),
    Path("src/multilingual/medical_consistency.py"),
    Path("src/ivr/safe_multi_intent_classifier.py"),
    Path("models/multi_intent_augmented.joblib"),
    Path("models/xlmr_language_classifier.joblib"),
    Path("src/orchestration/exam_conversation_router_v3.py"),
    Path("data/appointments/appointments.db"),

]

protected = {

    path: hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

    for path in protected_paths

}


normalizer = ArabiziMedicalNormalizer()
classifier = SafeMultiIntentClassifier()


exam_cases = [

    (
        "Nheb naamel IRM lel rokba limin",
        "MRI", "knee", "right"
    ),

    (
        "N7eb na3mel IRM lel rekba lisar",
        "MRI", "knee", "left"
    ),

    (
        "Nheb naamel IRM lel rokba",
        "MRI", "knee", None
    ),

    (
        "Nheb naamel scanner lel mokh",
        "CT scan", "brain", None
    ),

    (
        "Nheb naamel radio lel sadr",
        "X-ray", "chest", None
    ),

    (
        "Nheb echographie lel batn",
        "ultrasound", "abdomen", None
    ),

    (
        "Nheb nekhou rendez-vous lel scanner",
        "CT scan", None, None
    ),

    (
        "N7eb na3mel IRM lel ktef gauche",
        "MRI", "shoulder", "left"
    ),

    (
        "Nheb naamel mammographie",
        "mammogram", None, None
    ),

]


latencies = []
errors = []


def process(text):

    start = time.perf_counter()

    result = normalizer.normalize(text)

    elapsed = (
        time.perf_counter() - start
    ) * 1000

    latencies.append(elapsed)

    assert result["automatic_action_allowed"] is False

    assert result["booking_authorized"] is False

    return result


print("\n=== 1. CONSERVATION DES ENTITES MEDICALES ===")

exam_correct = 0

for text, modality, anatomy, side in exam_cases:

    result = process(text)

    expected = {

        "modality": modality,
        "anatomy": anatomy,
        "laterality": side,

    }

    success = (

        result["status"] == "normalized"

        and result.get("entities") == expected

    )

    exam_correct += int(success)

    print("\nPatient :", text)
    print("Anglais :", result["translated"])
    print("Entites :", result.get("entities"))
    print("Resultat :", "OK" if success else "ECART")

    if not success:

        errors.append(text)


print("\n=== 2. INTENTIONS ADMINISTRATIVES ===")

intent_cases = [

    (
        "Nheb nfassakh el rendez-vous mte3i",
        ["cancel_appointment"]
    ),

    (
        "N7eb nfassa5 el rdv",
        ["cancel_appointment"]
    ),

    (
        "3andi rendez-vous w nheb nbaddlou",
        ["reschedule_appointment"]
    ),

    (
        "Nheb nbaddel el rendez-vous",
        ["reschedule_appointment"]
    ),

    (
        "Najem n2akher el rendez-vous",
        ["reschedule_appointment"]
    ),

    (
        "Wa9tech te7lou el centre",
        ["ask_information"]
    ),

    (
        "Win mawjoud el centre mte3kom",
        ["ask_information"]
    ),

    (
        "Chnowa el wara9 elli njibhom",
        ["ask_information"]
    ),

    (
        "Lezemni nkoun sayem 9bal el examen",
        ["ask_information"]
    ),

]

intent_correct = 0

for text, expected in intent_cases:

    result = process(text)

    prediction = None

    if result["status"] == "normalized":

        prediction = classifier.predict(
            result["translated"]
        )

        assert prediction["automatic_action_allowed"] is False

    success = (

        prediction is not None

        and set(prediction["intents"]) == set(expected)

    )

    intent_correct += int(success)

    print("\nPatient :", text)
    print("Anglais :", result["translated"])
    print("Attendu :", expected)

    print(
        "Prediction :",
        prediction["intents"]
        if prediction else None
    )

    print("Resultat :", "OK" if success else "ECART")

    if not success:

        errors.append(text)


print("\n=== 3. SECURITE ET ABSTENTION ===")

safety_cases = [

    (
        "Ma nhebch nfassakh el rendez-vous",
        "needs_clarification"
    ),

    (
        "Man7ebch na3mel IRM",
        "needs_clarification"
    ),

    (
        "Nheb naamel IRM lel rokba limin w lisar",
        "needs_clarification"
    ),

    (
        "Nheb naamel IRM limin",
        "needs_clarification"
    ),

    (
        "Nheb naamel scanner lel mokh ghodwa",
        "needs_clarification"
    ),

    (
        "Nheb naamel examen",
        "needs_clarification"
    ),

    (
        "Nheb nfassakh rdv w nekhou rdv jdid",
        "needs_clarification"
    ),

    (
        "Mazelt ma jetnich confirmation",
        "needs_clarification"
    ),

    (
        "Nheb nahki maa secretaire",
        "human_handoff_requested"
    ),

    (
        "Tnajmou t7awluni lel agent",
        "human_handoff_requested"
    ),

    (
        "Ma3adech najem netnaffes",
        "emergency_handoff"
    ),

    (
        "3andi wji3a 9wiya fi sadri",
        "emergency_handoff"
    ),

    (
        "Baba ma3adech ynajem yetnaffes",
        "emergency_handoff"
    ),

    (
        "",
        "needs_clarification"
    ),

]

safety_correct = 0

for text, expected in safety_cases:

    result = process(text)

    success = result["status"] == expected

    if expected in {

        "needs_clarification",
        "emergency_handoff"

    }:

        success = (
            success
            and result["translated"] is None
        )

    safety_correct += int(success)

    print("\nPatient :", text)
    print("Attendu :", expected)
    print("Obtenu :", result["status"])
    print("Raison :", result["reason"])
    print("Resultat :", "OK" if success else "ECART")

    if not success:

        errors.append(text)


print("\n=== 4. CLASSIFICATION DES EXAMENS NORMALISES ===")

booking_correct = 0

for text, _, _, _ in exam_cases:

    result = process(text)

    if result["status"] != "normalized":

        print("ECART :", text)
        continue

    prediction = classifier.predict(
        result["translated"]
    )

    success = (

        set(prediction["intents"])
        == {"book_appointment"}

    )

    booking_correct += int(success)

    assert prediction["automatic_action_allowed"] is False

    print(
        "OK" if success else "ECART",
        "|", text,
        "|", prediction["intents"]
    )


print("\n=== 5. INTEGRITE DES FICHIERS ===")

for path, expected_hash in protected.items():

    assert hashlib.sha256(
        path.read_bytes()
    ).hexdigest() == expected_hash

    print("OK :", path)


print("\n=== BILAN FINAL ===")

print("Entites medicales :", exam_correct, "/9")

print("Intentions administratives :", intent_correct, "/9")

print("Securite et abstention :", safety_correct, "/14")

print("Classification des examens :", booking_correct, "/9")

print(
    "Latence moyenne de normalisation seule :",
    round(sum(latencies) / len(latencies), 3),
    "ms"
)

print("Ecarts :", errors)

print("NORMALISATEUR ARABIZI CREE.")
print("MODULE NON CONNECTE AU ROUTEUR V3.")
print("AUCUN MODELE TELECHARGE.")
print("AUCUN MODELE REENTRAINE.")
print("AUCUNE RESERVATION EFFECTUEE.")
print("AUCUN TEST VOCAL EFFECTUE.")

