from src.orchestration.intent_router import DialogueIntentRouter

print("=== TEST CONVERSATION SUR PLUSIEURS TOURS ===")

router = DialogueIntentRouter()

turns = [
    "I want to book an MRI appointment.",
    "I cannot breathe.",
    "I want to book an ultrasound appointment.",
]

for number, sentence in enumerate(turns, start=1):
    result = router.route(sentence)

    print(f"\n=== TOUR {number} ===")
    print("Patient :", sentence)
    print("Intentions :", result["intents"])
    print("Routes :", result["routes"])
    print("Statut :", result["status"])
    print("Etat dialogue :", router.dialogue.state.stage)

    if number == 1:
        assert result["routes"] == ["booking_flow"]
        assert router.dialogue.state.stage == "waiting_request"

    if number in (2, 3):
        assert result["routes"] == ["human_handoff"]
        assert result["status"] == "emergency_handoff"
        assert router.dialogue.state.stage == "human_transfer_required"

    assert result["automatic_action_allowed"] is False

print("\n=== RESULTAT ===")
print("Urgence prioritaire et persistante : OK")
print("Aucune action administrative executee : OK")
print("TOUS LES TESTS ONT REUSSI.")
