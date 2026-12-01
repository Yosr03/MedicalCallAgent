import hashlib
import time

from pathlib import Path

from src.multilingual.translation_guard import (
    check_translation
)


protected_paths = [

    Path("src/multilingual/medical_consistency.py"),
    Path("src/multilingual/translator.py"),
    Path("src/multilingual/english_exam_adapter.py"),
    Path("src/multilingual/arabizi_medical_normalizer.py"),
    Path("src/ivr/safe_multi_intent_classifier.py"),
    Path("src/orchestration/exam_conversation_router_v3.py"),
    Path("models/multi_intent_augmented.joblib"),
    Path("models/xlmr_language_classifier.joblib"),
    Path("data/appointments/appointments.db"),

]

protected = {

    path: hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

    for path in protected_paths

}


cases = [

    (
        "IRM du genou droit demain",
        "MRI of the right knee tomorrow",
        True
    ),

    (
        "IRM du genou gauche",
        "MRI of the left knee",
        True
    ),

    (
        "Scanner cerebral",
        "Brain CT scan",
        True
    ),

    (
        "Radiographie thoracique",
        "Chest X-ray",
        True
    ),

    (
        "Echographie abdominale",
        "Abdominal ultrasound",
        True
    ),

    (
        "Mammographie demain matin",
        "Mammogram tomorrow morning",
        True
    ),

    (
        "IRM de l'epaule gauche",
        "MRI of the left shoulder",
        True
    ),

    (
        "Scanner apres-demain",
        "CT scan the day after tomorrow",
        True
    ),

    (
        "IRM du genou droit",
        "MRI of the left knee",
        False
    ),

    (
        "IRM du genou",
        "MRI of the right knee",
        False
    ),

    (
        "IRM du genou gauche",
        "MRI of the knee",
        False
    ),

    (
        "IRM cerebrale",
        "Brain CT scan",
        False
    ),

    (
        "Scanner du thorax",
        "Abdominal CT scan",
        False
    ),

    (
        "IRM du genou",
        "MRI of the shoulder",
        False
    ),

    (
        "IRM demain",
        "MRI today",
        False
    ),

    (
        "IRM demain matin",
        "MRI tomorrow",
        False
    ),

    (
        "IRM apres-demain",
        "MRI tomorrow",
        False
    ),

    (
        "Je ne veux pas annuler mon rendez-vous",
        "I want to cancel my appointment",
        False
    ),

    (
        "IRM sans injection",
        "MRI with injection",
        False
    ),

    (
        "Je suis enceinte",
        "I am pregnant",
        True
    ),

    (
        "Je suis enceinte",
        "I need an appointment",
        False
    ),

    (
        "J'ai un pacemaker",
        "I have a pacemaker",
        True
    ),

    (
        "J'ai un pacemaker",
        "I have an appointment",
        False
    ),

    (
        "IRM avec produit de contraste",
        "MRI",
        False
    ),

    (
        "IRM du genou",
        "MRI of the knee with injection",
        False
    ),

    (
        "Je ne veux pas annuler",
        "I do not want to cancel",
        False
    ),

    (
        "IRM du genou",
        "",
        False
    ),

]


correct = 0
total = 0
latencies = []

print("\n=== CONTROLE BIDIRECTIONNEL ===")

for original, translated, expected in cases:

    for source, target, source_lang, target_lang in [

        (original, translated, "fr", "en"),
        (translated, original, "en", "fr"),

    ]:

        start = time.perf_counter()

        result = check_translation(
            source,
            target,
            source_lang,
            target_lang
        )

        latencies.append(
            (time.perf_counter() - start) * 1000
        )

        success = (
            result["consistent"] == expected
        )

        correct += int(success)
        total += 1

        print("\nDirection :", source_lang, "->", target_lang)
        print("Original :", source)
        print("Traduction :", target)
        print("Attendu :", expected)
        print("Obtenu :", result["consistent"])
        print("Problemes :", result["issues"])
        print("Resultat :", "OK" if success else "ECART")

        assert result["automatic_action_allowed"] is False

        assert result["booking_authorized"] is False


print("\n=== INTEGRITE ===")

for path, expected_hash in protected.items():

    assert hashlib.sha256(
        path.read_bytes()
    ).hexdigest() == expected_hash

    print("OK :", path)


print("\n=== BILAN FINAL ===")

print("Verifications correctes :", correct, "/", total)

print("Ecarts :", total - correct)

print(
    "Latence moyenne du controle seul :",
    round(sum(latencies) / len(latencies), 3),
    "ms"
)

assert correct == total

print("CONTROLE DE TRADUCTION VALIDE SUR LES CAS CIBLES.")
print("MODULE NON CONNECTE AU PIPELINE ACTIF.")
print("AUCUN MODELE MODIFIE.")
print("AUCUNE RESERVATION EFFECTUEE.")
print("AUCUN TEST VOCAL EFFECTUE.")

