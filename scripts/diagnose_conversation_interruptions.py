from src.orchestration.confirmation_interpreter import interpret_confirmation
from src.ivr.safe_multi_intent_classifier import SafeMultiIntentClassifier
from src.safety.multilingual_emergency import detect_multilingual_emergency

classifier = SafeMultiIntentClassifier()

sentences = [
    "No, I want a knee MRI instead.",
    "I want to change the examination.",
    "I want to speak to a human.",
    "Can I talk to an operator?",
    "Yes, but I need a different examination.",
    "No, that's wrong.",
    "Yes, I confirm.",
    "I cannot breathe.",
]

print("=== DIAGNOSTIC DES INTERRUPTIONS ===")

for sentence in sentences:
    print("\n" + "=" * 60)
    print("PATIENT :", sentence)

    confirmation = interpret_confirmation(sentence)
    intents = classifier.predict(sentence)
    emergency = detect_multilingual_emergency(sentence)

    print("CONFIRMATION :", confirmation)
    print("INTENTIONS :", intents.get("intents", []))
    print("STATUT INTENTIONS :", intents.get("status"))
    print("URGENCE :", emergency.get("emergency_detected"))

print("\nDIAGNOSTIC TERMINE.")
