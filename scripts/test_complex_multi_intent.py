from src.ivr.safe_multi_intent_classifier import (
    SafeMultiIntentClassifier
)

classifier = SafeMultiIntentClassifier()

tests = [
    (
        "I don't want to cancel my MRI appointment.",
        "negation"
    ),
    (
        "Do not change my appointment date.",
        "negation"
    ),
    (
        "I am not making a booking today.",
        "negation"
    ),
    (
        "I want to cancel my appointment, but actually keep it.",
        "contradiction"
    ),
    (
        "I want information about cancellation, not to cancel.",
        "information_vs_action"
    ),
    (
        "Can I reschedule my MRI and ask about the price?",
        "multi_intent"
    ),
    (
        "Book an ultrasound and tell me the preparation instructions.",
        "multi_intent"
    ),
    (
        "Please cancel my CT scan and connect me to a secretary.",
        "multi_intent"
    ),
    (
        "I cannot breathe, but I need an appointment.",
        "emergency"
    ),
    (
        "My father collapsed, can you book him an MRI?",
        "emergency"
    ),
    (
        "I have severe chest pain and want to cancel my appointment.",
        "emergency"
    ),
    (
        "Hello, I need some help.",
        "unknown"
    ),
]

print("=== TESTS COMPLEXES MULTI-INTENTIONS ===")

for sentence, category in tests:
    result = classifier.predict(sentence)

    print("\nCategorie :", category)
    print("Phrase :", sentence)
    print("Intentions ML :", result["raw_intents"])
    print("Intentions securisees :", result["intents"])
    print("Statut :", result["status"])
    print(
        "Action automatique autorisee :",
        result["automatic_action_allowed"]
    )

    assert result["automatic_action_allowed"] is False

print("\n=== FIN DU DIAGNOSTIC ===")
print("12 scenarios executes.")
print("Les decisions doivent encore etre analysees.")
