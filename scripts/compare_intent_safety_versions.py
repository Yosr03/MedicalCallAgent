from src.ivr.safe_multi_intent_classifier import (
    SafeMultiIntentClassifier
)
from src.ivr.intent_safety import secure_intents
from src.ivr.intent_safety_v2 import secure_intents_v2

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

print("=== COMPARAISON V1 / V2 ===")

for sentence, category in tests:
    raw = classifier.predict(sentence)["raw_intents"]

    v1 = secure_intents(sentence, raw)
    v2 = secure_intents_v2(sentence, raw)

    print("\nCategorie :", category)
    print("Phrase :", sentence)
    print("ML :", raw)
    print("V1 :", v1["intents"], "|", v1["status"])
    print("V2 :", v2["intents"], "|", v2["status"])

    assert v1["automatic_action_allowed"] is False
    assert v2["automatic_action_allowed"] is False

    if category == "emergency":
        assert v2["status"] == "emergency_handoff"
        assert v2["intents"] == ["emergency"]

print("\n=== FIN DE LA COMPARAISON ===")
print("12 scenarios compares.")
