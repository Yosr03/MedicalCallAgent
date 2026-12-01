from src.multilingual.english_exam_adapter import EnglishExamAdapter
from src.orchestration.dialogue_manager import DialogueManager

adapter = EnglishExamAdapter()

sentences = [
    "No, I want a knee MRI instead. right",
    "I want an MRI of my right knee.",
    "I want a right knee MRI instead.",
]

print("=== DIAGNOSTIC RECONSTRUCTION EXAMEN ===")

for sentence in sentences:
    dialogue = DialogueManager()
    result = adapter.process(sentence, dialogue=dialogue)

    print("\n" + "=" * 60)
    print("PATIENT :", sentence)
    print("TRADUCTION :", result.get("translated"))
    print("STATUT :", result.get("status"))
    print("RAISON :", result.get("reason"))
    print("EXAMEN :", result.get("exam"))
    print("COHERENCE :", result.get("consistency"))
    print("ETAT :", dialogue.state.stage)

    assert result.get("booking_authorized") is False

print("\nDIAGNOSTIC TERMINE.")
print("AUCUNE RESERVATION EFFECTUEE.")
