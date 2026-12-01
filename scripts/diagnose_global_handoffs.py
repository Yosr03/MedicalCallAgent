from src.orchestration.exam_conversation_router_v3 import (
    ExamConversationRouterV3
)

print("=== DIAGNOSTIC GLOBAL DES TRANSFERTS ===")

scenarios = [
    {
        "name": "Demande humaine des le debut",
        "setup": [],
        "request": "I want to speak to a human.",
    },
    {
        "name": "Demande humaine pendant confirmation",
        "setup": ["I want to book a brain MRI appointment."],
        "request": "I want to speak to a human.",
    },
    {
        "name": "Demande humaine apres confirmation",
        "setup": [
            "I want to book a brain MRI appointment.",
            "Yes, I confirm.",
        ],
        "request": "I want to speak to a human.",
    },
    {
        "name": "Urgence des le debut",
        "setup": [],
        "request": "I cannot breathe.",
    },
    {
        "name": "Urgence apres confirmation",
        "setup": [
            "I want to book a brain MRI appointment.",
            "Yes, I confirm.",
        ],
        "request": "I cannot breathe.",
    },
]

for scenario in scenarios:
    print("\n" + "=" * 60)
    print("SCENARIO :", scenario["name"])

    router = ExamConversationRouterV3()

    for message in scenario["setup"]:
        setup_result = router.process(message)
        print("Preparation :", message, "=>", setup_result.get("status"))

    result = router.process(scenario["request"])
    state = router.router.dialogue.state

    print("Patient :", scenario["request"])
    print("Statut :", result.get("status"))
    print("Etat :", state.stage)
    print("Examen :", state.exam)
    print("Confirme :", state.confirmed)
    print("Reservation autorisee :", result.get("booking_authorized"))

    assert result.get("booking_authorized") is False, (
        "SECURITE : reservation autorisee"
    )

    if state.stage == "human_transfer_required":
        followup = router.process("Yes, I confirm.")
        print("Apres transfert :", followup.get("status"))

        assert followup.get("booking_authorized") is False
        assert state.confirmed is False

print("\nDIAGNOSTIC TERMINE.")
print("Les resultats seront analyses avant correction.")
print("AUCUNE RESERVATION EFFECTUEE.")
