import inspect

from src.safety.multilingual_emergency import (
    detect_multilingual_emergency
)
from src.ivr.intent_safety import secure_intents

sentences = [
    "I do not want to cancel my appointment.",
    "Please do not cancel my appointment.",
    "I am not booking an appointment today.",
    "I want to book an MRI appointment.",
    "I cannot breathe.",
    "There is a lot of blood and it will not stop.",
]

print("=== DIAGNOSTIC DES FAUX POSITIFS ===")

for sentence in sentences:
    result = detect_multilingual_emergency(sentence)

    print("\nPhrase :", sentence)
    print("Urgence detectee :", result)

print("\n=== CODE DU DETECTEUR MULTILINGUE ===")
print(inspect.getsource(detect_multilingual_emergency))

print("\n=== MODULE COMPLET ===")
print(inspect.getsource(inspect.getmodule(detect_multilingual_emergency)))

print("\n=== VERIFICATION DU FILTRE ===")
print(
    secure_intents(
        "I do not want to cancel my appointment.",
        ["cancel_appointment"]
    )
)
