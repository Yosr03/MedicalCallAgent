from src.orchestration.exam_conversation_router_v3 import (
    ExamConversationRouterV3
)

print("=== TESTS DE NON-REGRESSION V3 ===")

def verify(condition, message):
    if not condition:
        raise AssertionError(message)


# SCENARIO 1 : changement d'examen avec laterality
print("\nSCENARIO 1 : changement + laterality")

router = ExamConversationRouterV3()

steps = [
    ("I want to book a brain MRI appointment.", "waiting_confirmation"),
    ("No, I want a knee MRI instead.", "waiting_laterality"),
    ("My right knee.", "waiting_confirmation"),
    ("Yes, I confirm.", "exam_confirmed"),
]

for text, expected in steps:
    result = router.process(text)
    print(text, "=>", result["status"])
    verify(result["status"] == expected, "Scenario 1 : statut incorrect")
    verify(result["booking_authorized"] is False, "Reservation non autorisee")

verify(
    router.router.dialogue.state.exam["exam_id"] == "EX011",
    "Scenario 1 : mauvais examen final"
)


# SCENARIO 2 : nouvelle demande pendant clarification
print("\nSCENARIO 2 : nouvelle demande")

router = ExamConversationRouterV3()
router.clarifier.start("I want a knee MRI.")

result = router.process("Actually, I want a brain MRI instead.")

print("Resultat :", result["status"])

verify(result["status"] == "waiting_confirmation", "Scenario 2")
verify(router.router.dialogue.state.exam["exam_id"] == "EX002", "Scenario 2")


# SCENARIO 3 : urgence pendant clarification
print("\nSCENARIO 3 : urgence")

router = ExamConversationRouterV3()
router.clarifier.start("I want a knee MRI.")

result = router.process("I cannot breathe.")

print("Resultat :", result["status"])

verify(result["status"] == "emergency_handoff", "Scenario 3")
verify(router.router.dialogue.state.stage == "human_transfer_required", "Scenario 3")

followup = router.process("Yes, I confirm.")

verify(followup["booking_authorized"] is False, "Scenario 3")
verify(router.router.dialogue.state.confirmed is False, "Scenario 3")


# SCENARIO 4 : transfert humain pendant clarification
print("\nSCENARIO 4 : transfert humain")

router = ExamConversationRouterV3()
router.clarifier.start("I want a knee MRI.")

result = router.process("I want to speak to a human.")

print("Resultat :", result["status"])

verify(result["status"] == "human_handoff_requested", "Scenario 4")
verify(router.router.dialogue.state.stage == "human_transfer_required", "Scenario 4")

followup = router.process("My right knee.")

verify(followup["booking_authorized"] is False, "Scenario 4")
verify(router.router.dialogue.state.confirmed is False, "Scenario 4")


# SCENARIO 5 : ambiguite
print("\nSCENARIO 5 : ambiguite")

router = ExamConversationRouterV3()
router.clarifier.start("I want a knee MRI.")

result = router.process("Right and left.")

print("Resultat :", result["status"])

verify(result["status"] == "waiting_laterality", "Scenario 5")
verify(router.clarifier.pending_request is not None, "Scenario 5")


print("\n========================================")
print("5 SCENARIOS DE NON-REGRESSION REUSSIS.")
print("AUCUNE RESERVATION EFFECTUEE.")
print("AUCUN TRANSFERT TELEPHONIQUE REEL EFFECTUE.")
