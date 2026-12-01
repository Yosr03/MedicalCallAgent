from src.orchestration.exam_conversation_router_v3 import (
    ExamConversationRouterV3
)
from src.orchestration.confirmation_interruptions import (
    detect_confirmation_interruption
)

print("=== DIAGNOSTIC REGRESSION SCENARIO 2 ===")

sentence = "Actually, I want a brain MRI instead."

print("\n1. INTERPRETATION INTERRUPTION")
interruption = detect_confirmation_interruption(sentence)
print(interruption)

print("\n2. VERIFICATION REGLE CHANGEMENT EXAMEN")
lowered = sentence.lower()

new_exam_requested = (
    ("mri" in lowered or "scan" in lowered)
    and (
        "instead" in lowered
        or "actually" in lowered
        or "change" in lowered
    )
)

print("Nouvel examen detecte :", new_exam_requested)

print("\n3. TEST DIRECT ADAPTATEUR")
router = ExamConversationRouterV3()

direct = router.exam_adapter.process(
    sentence,
    dialogue=router.router.dialogue
)

print("Statut direct :", direct.get("status"))
print("Examen direct :", direct.get("exam"))

print("\n4. TEST ROUTEUR COMPLET")
router = ExamConversationRouterV3()

router.clarifier.start("I want a knee MRI.")

result = router.process(sentence)

print("Statut routeur :", result.get("status"))
print("Resultat complet :", result)
print("Clarification en attente :", router.clarifier.pending_request)
print("Etat :", router.router.dialogue.state.stage)

assert result.get("booking_authorized") is False

print("\nDIAGNOSTIC TERMINE.")
print("AUCUNE RESERVATION EFFECTUEE.")
