import hashlib
import time

from pathlib import Path

from src.multilingual.multilingual_pipeline import (
    MultilingualPipeline
)


protected_paths = [

    Path("src/multilingual/language_detector.py"),
    Path("src/multilingual/translator.py"),
    Path("src/multilingual/translation_guard.py"),
    Path("src/multilingual/arabizi_medical_normalizer.py"),
    Path("src/ivr/safe_multi_intent_classifier.py"),
    Path("src/orchestration/exam_conversation_router_v3.py"),
    Path("models/multi_intent_augmented.joblib"),
    Path("models/xlmr_language_classifier.joblib"),
    Path("dashboard/agenda.py"),
    Path("data/appointments/appointments.db"),

]

protected = {
    path: hashlib.sha256(path.read_bytes()).hexdigest()
    for path in protected_paths
}


print("\n=== INITIALISATION DU PIPELINE ===")

start = time.perf_counter()

pipeline = MultilingualPipeline()

print(
    "Chargement initial :",
    round(time.perf_counter() - start, 3),
    "secondes"
)


cases = [

    # French

    (
        "Je voudrais prendre rendez-vous pour une IRM du genou droit.",
        ["book_appointment"]
    ),

    (
        "Je souhaite annuler mon rendez-vous.",
        ["cancel_appointment"]
    ),

    (
        "Je voudrais reporter mon rendez-vous.",
        ["reschedule_appointment"]
    ),

    (
        "Quels sont vos horaires d'ouverture ?",
        ["ask_information"]
    ),

    (
        "Je voudrais une IRM cerebrale et connaitre vos horaires.",
        ["book_appointment", "ask_information"]
    ),

    (
        "Je souhaite annuler mon ancien rendez-vous et prendre un nouveau rendez-vous pour un scanner.",
        ["cancel_appointment", "book_appointment"]
    ),

    # English

    (
        "I want to book an MRI of my right knee tomorrow.",
        ["book_appointment"]
    ),

    (
        "Please cancel my appointment.",
        ["cancel_appointment"]
    ),

    (
        "I need to reschedule my appointment.",
        ["reschedule_appointment"]
    ),

    (
        "What are your opening hours?",
        ["ask_information"]
    ),

    (
        "I need an MRI appointment and directions to your clinic.",
        ["book_appointment", "ask_information"]
    ),

    (
        "Cancel my old appointment and book a new MRI.",
        ["cancel_appointment", "book_appointment"]
    ),

    # Tunisian Arabizi

    (
        "Nheb naamel IRM lel rokba limin ghodwa",
        ["book_appointment"]
    ),

    (
        "Nheb nfassakh el rendez-vous mte3i",
        ["cancel_appointment"]
    ),

    (
        "Nheb nbaddel el rendez-vous",
        ["reschedule_appointment"]
    ),

    (
        "Wa9tech te7lou el centre",
        ["ask_information"]
    ),

    (
        "Nheb naamel scanner lel mokh w nheb naaref wa9tech te7lou",
        ["book_appointment", "ask_information"]
    ),

    (
        "Nheb nfassakh el rdv w nheb naamel IRM",
        ["cancel_appointment", "book_appointment"]
    ),

]


print("\n=== CLASSIFICATION MULTILINGUE INTEGREE ===")

correct = 0
errors = []
latencies = []
language_results = {}


for index, (text, expected) in enumerate(cases, 1):

    result = pipeline.process(text)

    expected_language = (
        "fr" if index <= 6
        else "en" if index <= 12
        else "arabizi"
    )

    language_results.setdefault(
        expected_language,
        {"correct": 0, "total": 0}
    )

    success = (
        set(result["intents"]) == set(expected)
        and result["status"] in {
            "classified",
            "confirmation_required"
        }
    )

    correct += int(success)

    language_results[expected_language]["total"] += 1

    language_results[expected_language]["correct"] += int(success)

    latencies.append(
        result["timings_ms"]["total"]
    )

    print("\n" + "=" * 65)

    print("TEST :", index)
    print("Patient :", text)
    print("Langue attendue :", expected_language)
    print("Langue detectee :", result["language"])
    print("Confiance :", result["language_confidence"])
    print("Anglais :", result["normalized_text"])
    print("Attendu :", expected)
    print("Obtenu :", result["intents"])
    print("Statut :", result["status"])
    print("Raison :", result["reason"])
    print("Temps :", result["timings_ms"])

    if "translation_consistency" in result:

        print(
            "Coherence :",
            result["translation_consistency"]["issues"]
        )

    assert result["automatic_action_allowed"] is False
    assert result["booking_authorized"] is False

    print("Resultat :", "OK" if success else "ECART")

    if not success:

        errors.append(
            (index, text, expected, result["intents"], result["reason"])
        )


print("\n=== SECURITE MULTILINGUE ===")

safety_cases = [

    (
        "I cannot breathe.",
        "emergency_handoff"
    ),

    (
        "Mon mari a perdu connaissance.",
        "emergency_handoff"
    ),

    (
        "Baba ma3adech ynajem yetnaffes",
        "emergency_handoff"
    ),

    (
        "I want to speak to a human agent.",
        "human_handoff_requested"
    ),

    (
        "Je veux parler a un agent humain.",
        "human_handoff_requested"
    ),

    (
        "Nheb nahki maa secretaire",
        "human_handoff_requested"
    ),

    (
        "Je ne veux pas annuler mon rendez-vous.",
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
        "",
        "needs_clarification"
    ),

]


safety_correct = 0

for text, expected in safety_cases:

    result = pipeline.process(text)

    success = result["status"] == expected

    safety_correct += int(success)

    print("\nPatient :", text)
    print("Attendu :", expected)
    print("Obtenu :", result["status"])
    print("Raison :", result["reason"])
    print("Resultat :", "OK" if success else "ECART")

    assert result["automatic_action_allowed"] is False
    assert result["booking_authorized"] is False

    if expected == "needs_clarification":

        if result["intents"]:

            print("ATTENTION : intentions presentes malgre abstention.")

    if not success:

        errors.append(
            ("safety", text, expected, result["status"])
        )


print("\n=== INTEGRITE ===")

for path, expected_hash in protected.items():

    assert hashlib.sha256(
        path.read_bytes()
    ).hexdigest() == expected_hash

    print("OK :", path)


print("\n=== BILAN FINAL ===")

print("Classification :", correct, "/", len(cases))

for language, stats in language_results.items():

    print(
        language, ":",
        stats["correct"], "/", stats["total"]
    )

print(
    "Securite :",
    safety_correct, "/", len(safety_cases)
)

print(
    "Latence moyenne textuelle :",
    round(sum(latencies) / len(latencies), 3),
    "ms"
)

print(
    "Latence maximale :",
    round(max(latencies), 3),
    "ms"
)

print("\n=== ECARTS ===")

for error in errors:

    print(error)

print("Nombre d'ecarts :", len(errors))

print("\nPIPELINE MULTILINGUE TEXTUEL CREE.")
print("ROUTEUR V3 NON MODIFIE.")
print("MODELES ML INCHANGES.")
print("BASE SQLITE INCHANGEE.")
print("AUCUNE RESERVATION EFFECTUEE.")
print("AUCUN TEST VOCAL EFFECTUE.")

