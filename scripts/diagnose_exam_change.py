from src.multilingual.english_exam_adapter import EnglishExamAdapter
from src.orchestration.dialogue_manager import DialogueManager

adapter = EnglishExamAdapter()

sentences = [
    "No, I want a knee MRI instead.",
    "I want a knee MRI.",
    "I need an MRI of my right knee.",
]

print("=== DIAGNOSTIC CHANGEMENT D'EXAMEN ===")

for sentence in sentences:
    dialogue = DialogueManager()

    result = adapter.process(
        sentence,
        dialogue=dialogue,
    )

    print("\n" + "=" * 60)
    print("PATIENT :", sentence)
    print("TRADUCTION :", result.get("translated"))
    print("STATUT :", result.get("status"))
    print("RAISON :", result.get("reason"))
    print("EXAMEN :", result.get("exam"))
    print("COHERENCE :", result.get("consistency"))
    print("ETAT DIALOGUE :", dialogue.state.stage)

    assert result.get("booking_authorized") is False

print("\nDIAGNOSTIC TERMINE.")
print("AUCUNE RESERVATION EFFECTUEE.")
