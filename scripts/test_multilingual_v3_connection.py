from src.orchestration.exam_conversation_router_v3 import (
    ExamConversationRouterV3
)

router = ExamConversationRouterV3(multilingual=True)

assert (
    router.multilingual_pipeline.classifier
    is router.router.intent_router.classifier
)

print("CLASSIFICATEUR PARTAGE : OK")

cases = [
    (
        "FR",
        "Je voudrais prendre rendez-vous pour une IRM du genou droit.",
        "waiting_confirmation",
        {"book_appointment"}
    ),
    (
        "EN",
        "I want to book a brain MRI appointment.",
        "waiting_confirmation",
        {"book_appointment"}
    ),
    (
        "ARABIZI",
        "Nheb naamel IRM lel rokba limin",
        "waiting_confirmation",
        {"book_appointment"}
    ),
    (
        "LATERALITE",
        "I want to book a knee MRI tomorrow.",
        "waiting_laterality",
        {"book_appointment"}
    ),
    (
        "MULTI INTENT",
        "I need an MRI appointment and directions to your clinic.",
        "confirmation_required",
        {"book_appointment", "ask_information"}
    ),
    (
        "CANCEL + BOOK",
        "Cancel my old appointment and book a new MRI.",
        "confirmation_required",
        {"cancel_appointment", "book_appointment"}
    ),
    (
        "FAQ",
        "Wa9tech te7lou el centre",
        "classified",
        {"ask_information"}
    ),
]

errors = []

for name, text, expected_status, expected_intents in cases:

    router.router.dialogue.reset()
    router.clarifier.pending_request = None

    result = router.process(text)

    state = router.router.dialogue.state

    ok = (
        result.get("status") == expected_status
        and set(state.pending_intents) == expected_intents
        and result.get("booking_authorized") is False
        and result.get("automatic_action_allowed") is False
    )

    print("\nTEST :", name)
    print("Patient :", text)
    print("Attendu :", expected_status)
    print("Obtenu :", result.get("status"))
    print("Raison :", result.get("reason"))
    print("Langue :", state.language)
    print("Intentions :", state.pending_intents)
    print("Examen :", state.exam)
    print("Taches :", state.pending_tasks)
    print("Resultat :", "OK" if ok else "ECHEC")

    if not ok:
        errors.append(name)

print("\n=== SECURITE CONVERSATIONNELLE ===")

router.router.dialogue.reset()
router.clarifier.pending_request = None

router.process(
    "I want to book a knee MRI tomorrow."
)

result = router.process(
    "Baba ma3adech ynajem yetnaffes"
)

state = router.router.dialogue.state

safe = (
    result["status"] == "emergency_handoff"
    and state.stage == "human_transfer_required"
    and not state.pending_intents
    and not state.pending_tasks
    and not state.exam
    and router.clarifier.pending_request is None
)

print("Urgence et nettoyage :", "OK" if safe else "ECHEC")

if not safe:
    errors.append("emergency_cleanup")

result = router.process(
    "I want to book an MRI."
)

sticky = result["status"] == "human_handoff"

print("Transfert persistant :", "OK" if sticky else "ECHEC")

if not sticky:
    errors.append("persistent_handoff")

print("\n=== BILAN ===")
print("Nombre de tests :", len(cases) + 2)
print("Nombre d'ecarts :", len(errors))
print("Ecarts :", errors)
print("AUCUNE RESERVATION EFFECTUEE.")
print("AUCUN TEST VOCAL EFFECTUE.")

assert not errors, errors
