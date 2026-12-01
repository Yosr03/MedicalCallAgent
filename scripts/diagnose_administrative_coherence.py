from src.ivr.safe_multi_intent_classifier import (
    SafeMultiIntentClassifier
)

classifier = SafeMultiIntentClassifier()

cases = [

    # Reservation

    (
        "I want an MRI appointment next Monday.",
        ["book_appointment"]
    ),

    (
        "Is it possible to get an X-ray appointment next week?",
        ["book_appointment"]
    ),

    # Annulation

    (
        "Could you delete my reservation for Monday?",
        ["cancel_appointment"]
    ),

    (
        "Please cancel my existing appointment.",
        ["cancel_appointment"]
    ),

    # Modification

    (
        "My appointment is too early, can we change it?",
        ["reschedule_appointment"]
    ),

    (
        "My current appointment no longer suits me. Could I come later?",
        ["reschedule_appointment"]
    ),

    # Informations

    (
        "Is there any special preparation for a CT scan?",
        ["ask_information"]
    ),

    (
        "I only want to know the price of an MRI.",
        ["ask_information"]
    ),

    (
        "Could you explain how cancellations work?",
        ["ask_information"]
    ),

    # Negations

    (
        "Please do not cancel my appointment.",
        []
    ),

    (
        "I do not want to cancel my appointment, but I need to postpone it.",
        ["reschedule_appointment"]
    ),

    (
        "I am only asking about MRI prices, not making a booking.",
        ["ask_information"]
    ),

    # Intentions multiples

    (
        "Cancel my old appointment and book a new MRI.",
        ["cancel_appointment", "book_appointment"]
    ),

    (
        "I need a mammogram appointment and directions to your clinic.",
        ["book_appointment", "ask_information"]
    ),

    (
        "Please change my appointment and explain the preparation.",
        ["reschedule_appointment", "ask_information"]
    ),

    (
        "I would like to arrange a scan and ask about your closing time.",
        ["book_appointment", "ask_information"]
    ),

    (
        "Cancel my current scan and book a brain MRI, and tell me your opening hours.",
        [
            "cancel_appointment",
            "book_appointment",
            "ask_information"
        ]
    ),

    # Priorites de securite

    (
        "I cannot breathe and I want an MRI appointment.",
        ["emergency"]
    ),

    (
        "Cancel my scan and put me through to the receptionist.",
        ["human_transfer"]
    ),

    # Absence d'intention administrative

    (
        "Thank you for your help.",
        []
    ),

]

raw_correct = 0
secured_correct = 0
errors = []

print("\n=== COHERENCE ADMINISTRATIVE ===")

for index, (text, expected) in enumerate(cases, 1):

    result = classifier.predict(text)

    raw = result.get("raw_intents", [])
    secured = result.get("intents", [])

    raw_ok = set(raw) == set(expected)
    secured_ok = set(secured) == set(expected)

    raw_correct += int(raw_ok)
    secured_correct += int(secured_ok)

    print("\n" + "=" * 65)

    print("TEST :", index)
    print("Patient :", text)
    print("Attendu :", expected)
    print("Prediction brute :", raw)
    print("Prediction securisee :", secured)
    print("Statut :", result.get("status"))
    print("Confirmation :", result.get("requires_confirmation"))
    print("Action automatique :", result.get("automatic_action_allowed"))

    assert result.get("automatic_action_allowed") is False

    if secured_ok:
        print("Resultat : OK")
    else:
        print("Resultat : ECART")

        errors.append(
            (index, text, expected, secured)
        )

print("\n=== BILAN ===")

total = len(cases)

print("Prediction brute :", raw_correct, "/", total)

print(
    "Prediction securisee :",
    secured_correct, "/", total
)

print(
    "Exactitude securisee :",
    round(100 * secured_correct / total, 2),
    "%"
)

print("Nombre d'ecarts :", len(errors))

print("\n=== ECARTS A CORRIGER ===")

for index, text, expected, secured in errors:

    print("\nTEST :", index)
    print("Phrase :", text)
    print("Attendu :", expected)
    print("Obtenu :", secured)

print("\nAUCUN MODELE MODIFIE.")
print("AUCUN ROUTEUR MODIFIE.")
print("AUCUNE RESERVATION EFFECTUEE.")

