from src.orchestration.exam_conversation_router_v3 import (
    ExamConversationRouterV3
)

tests = [
    ("I cannot breathe.", "emergency_handoff"),
    ("I want to speak to a human.", "human_handoff_requested"),
    ("Right and left.", "waiting_laterality"),
    ("Maybe.", "waiting_laterality"),
]

print("=== TESTS INTERRUPTIONS PENDANT CLARIFICATION ===")

for sentence, expected in tests:
    router = ExamConversationRouterV3()

    # Simuler une clarification deja en cours.
    router.clarifier.start("I want a knee MRI.")

    result = router.process(sentence)
    state = router.router.dialogue.state

    print("\n" + "=" * 55)
    print("Patient :", sentence)
    print("Statut :", result.get("status"))
    print("Attendu :", expected)
    print("Etat :", state.stage)
    print("Examen :", state.exam)

    assert result["status"] == expected
    assert result["booking_authorized"] is False
    assert state.confirmed is False
    assert state.exam == {}

    if expected in {"emergency_handoff", "human_handoff_requested"}:
        assert state.stage == "human_transfer_required"
        assert router.clarifier.pending_request is None

        # Verifier que le transfert bloque toute confirmation.
        followup = router.process("Yes, I confirm.")
        assert followup["booking_authorized"] is False
        assert state.confirmed is False
        assert state.stage == "human_transfer_required"

    else:
        assert router.clarifier.pending_request is not None

print("\nTOUS LES TESTS D'INTERRUPTION ONT REUSSI.")
print("AUCUNE RESERVATION EFFECTUEE.")
print("AUCUN TRANSFERT TELEPHONIQUE REEL EFFECTUE.")
