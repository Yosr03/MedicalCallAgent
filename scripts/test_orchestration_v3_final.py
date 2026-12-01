from src.orchestration.exam_conversation_router_v3 import ExamConversationRouterV3

print("=== VALIDATION ORCHESTRATION V3 ===")

passed = 0

def check(name, messages, expected_status, expected_exam=None,
          expected_reason=None, pending=None):
    global passed

    router = ExamConversationRouterV3()
    result = None

    for message in messages:
        result = router.process(message)

        assert result.get("booking_authorized") is False, (
            f"{name}: reservation non autorisee"
        )

    state = router.router.dialogue.state

    assert result["status"] == expected_status, (
        f"{name}: attendu {expected_status}, obtenu {result['status']}"
    )

    if expected_exam is not None:
        assert state.exam["exam_id"] == expected_exam, (
            f"{name}: mauvais examen"
        )

    if expected_reason is not None:
        assert result.get("handoff_reason") == expected_reason, (
            f"{name}: mauvais motif de transfert"
        )
        assert state.stage == "human_transfer_required"
        assert state.confirmed is False

        # Un transfert ne doit jamais etre annule par confirmation.
        followup = router.process("Yes, I confirm.")
        assert followup["booking_authorized"] is False
        assert state.stage == "human_transfer_required"
        assert state.confirmed is False

    if pending is not None:
        assert (
            router.clarifier.pending_request is not None
        ) == pending, f"{name}: etat de clarification incorrect"

    passed += 1
    print(f"[OK] {name} -> {result['status']}")


check(
    "1. Conversation complete",
    [
        "I want to book a brain MRI appointment.",
        "No, I want a knee MRI instead.",
        "My right knee.",
        "Yes, I confirm.",
    ],
    "exam_confirmed",
    expected_exam="EX011",
    pending=False,
)

check(
    "2. Changement pendant clarification",
    [
        "I want a knee MRI.",
        "Actually, I want a brain MRI instead.",
    ],
    "waiting_confirmation",
    expected_exam="EX002",
    pending=False,
)

check(
    "3. Reponse ambigue",
    ["I want a knee MRI.", "Maybe."],
    "waiting_laterality",
    pending=True,
)

check(
    "4. Deux lateralites",
    ["I want a knee MRI.", "Right and left."],
    "waiting_laterality",
    pending=True,
)

check(
    "5. Transfert humain initial",
    ["I want to speak to a human."],
    "human_handoff_requested",
    expected_reason="human_request",
)

check(
    "6. Transfert apres confirmation",
    [
        "I want to book a brain MRI appointment.",
        "Yes, I confirm.",
        "I want to speak to a human.",
    ],
    "human_handoff_requested",
    expected_reason="human_request",
)

check(
    "7. Urgence initiale",
    ["I cannot breathe."],
    "emergency_handoff",
    expected_reason="emergency",
)

check(
    "8. Urgence apres confirmation",
    [
        "I want to book a brain MRI appointment.",
        "Yes, I confirm.",
        "I cannot breathe.",
    ],
    "emergency_handoff",
    expected_reason="emergency",
)

print("\n========================================")
print(f"RESULTAT : {passed}/8 SCENARIOS REUSSIS")
print("AUCUNE RESERVATION EFFECTUEE.")
print("AUCUN TRANSFERT TELEPHONIQUE REEL.")
