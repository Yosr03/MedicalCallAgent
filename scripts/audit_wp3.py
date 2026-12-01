from src.ivr.qualification import qualify_request
from src.safety.emergency_detector import detect_emergency
from src.orchestration.dialogue_manager import DialogueManager

cases = [
    ("Je voudrais prendre un rendez-vous pour une IRM",
     "new_appointment"),
    ("Je souhaite annuler mon rendez-vous",
     "existing_appointment"),
    ("Quels sont vos horaires ?",
     "general_information"),
    ("Je veux parler à un conseiller",
     "human_transfer"),
    ("Je voudrais reporter mon rendez-vous",
     "existing_appointment"),
    ("Où se trouve votre centre ?",
     "general_information"),
]

print("\n=== TEST QUALIFICATION WP3 ===")

passed = 0

for phrase, expected in cases:
    result = qualify_request(phrase)
    ok = result == expected
    passed += ok

    print(
        "OK" if ok else "ECHEC",
        "|", phrase,
        "| obtenu :", result
    )

print(f"\nQualification : {passed}/{len(cases)}")

print("\n=== TEST URGENCES ===")

emergencies = [
    "J'ai une douleur thoracique",
    "Je n'arrive pas à respirer",
    "Je fais un saignement abondant",
    "Je n'arrive plus à respirer",
]

for phrase in emergencies:
    result = detect_emergency(phrase)
    print(
        phrase,
        "->",
        result["emergency_detected"]
    )

print("\n=== TEST DIALOGUE ===")

manager = DialogueManager()

emergency = manager.check_emergency(
    "J'ai une douleur thoracique"
)

print("Urgence :", emergency)
print("Etat :", manager.get_state().stage)
print("Confirmation bloquee :", not manager.confirm_exam())

print("\nAucun fichier du projet modifie.")
