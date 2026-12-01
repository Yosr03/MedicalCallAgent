from src.multilingual.english_exam_adapter import EnglishExamAdapter
from src.orchestration.dialogue_manager import DialogueManager

print("=== TEST CONVERSATION MULTI-TOURS ===")

adapter = EnglishExamAdapter()
dialogue = DialogueManager()

print("\n=== SCENARIO 1 : CONFIRMATION ===")

request = "I need a brain MRI."
result = adapter.process(request, dialogue=dialogue)

print("Patient :", request)
print("Examen :", result["exam"])
print("Etat :", dialogue.state.stage)

assert dialogue.state.stage == "waiting_confirmation"
assert dialogue.state.confirmed is False

# Simulation d'une confirmation explicite du patient.
# Ce n'est pas encore une reconnaissance automatique de "Yes".
confirmed = dialogue.confirm_exam()

print("\nPatient : Yes, I confirm.")
print("Confirmation acceptee :", confirmed)
print("Etat :", dialogue.state.stage)
print("Confirme :", dialogue.state.confirmed)

assert confirmed is True
assert dialogue.state.stage == "exam_confirmed"
assert dialogue.state.confirmed is True

print("\n=== SCENARIO 2 : URGENCE AVANT CONFIRMATION ===")

dialogue.reset()

request = "I need an abdominal ultrasound."
result = adapter.process(request, dialogue=dialogue)

print("Patient :", request)
print("Etat :", dialogue.state.stage)

assert dialogue.state.stage == "waiting_confirmation"

emergency_text = "I cannot breathe."
emergency = dialogue.check_emergency(emergency_text)

print("\nPatient :", emergency_text)
print("Urgence detectee :", emergency)
print("Etat :", dialogue.state.stage)

assert emergency is True
assert dialogue.state.stage == "human_transfer_required"

confirmed = dialogue.confirm_exam()

print("\nTentative de confirmation :", confirmed)
print("Examen conserve :", dialogue.state.exam)
print("Confirme :", dialogue.state.confirmed)

assert confirmed is False
assert dialogue.state.exam == {}
assert dialogue.state.confirmed is False

print("\n=== SCENARIO 3 : REJET DE L'EXAMEN ===")

dialogue.reset()

result = adapter.process(
    "I need a brain MRI.",
    dialogue=dialogue,
)

assert dialogue.state.stage == "waiting_confirmation"

dialogue.reject_exam()

print("Etat apres rejet :", dialogue.state.stage)
print("Examen :", dialogue.state.exam)
print("Confirme :", dialogue.state.confirmed)

assert dialogue.state.stage == "waiting_request"
assert dialogue.state.exam == {}
assert dialogue.state.confirmed is False

print("\nTOUS LES TESTS MULTI-TOURS ONT REUSSI.")
print("AUCUNE RESERVATION EFFECTUEE.")
