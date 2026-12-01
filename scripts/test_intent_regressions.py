from src.ivr.safe_multi_intent_classifier import SafeMultiIntentClassifier

classifier = SafeMultiIntentClassifier()

tests = [
    ("Please cancel my appointment.", "simple_cancel"),
    ("I want to keep my appointment but cancel the second one.", "mixed_cancel"),
    ("I don't want to cancel, I want to reschedule.", "mixed_negation"),
    ("I want information about cancellation.", "information_only"),
    ("Can you tell me the cancellation policy?", "information_only"),
    ("I want to book an MRI and know the price.", "multi_intent"),
    ("Do not cancel my appointment.", "negated_cancel"),
    ("I want to change my appointment, not cancel it.", "reschedule_not_cancel"),
    ("I want to cancel my appointment, but actually keep it.", "contradiction"),
    ("I cannot breathe and need an appointment.", "emergency"),
    ("My mother collapsed and is unresponsive.", "emergency"),
    ("Hello, I need some help.", "unknown"),
]

print("=== TESTS DE NON-REGRESSION ===")

for sentence, category in tests:
    result = classifier.predict(sentence)

    print("\nCategorie :", category)
    print("Phrase :", sentence)
    print("ML :", result["raw_intents"])
    print("Securise :", result["intents"])
    print("Statut :", result["status"])
    print("Action autorisee :", result["automatic_action_allowed"])

    assert result["automatic_action_allowed"] is False

print("\n12 scenarios executes.")
print("Analyse des decisions necessaire.")
