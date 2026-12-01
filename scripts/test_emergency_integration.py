import hashlib

from pathlib import Path
from unittest.mock import patch

from src.safety.multilingual_emergency import (
    detect_multilingual_emergency
)

from src.ivr.intent_safety_v2 import (
    secure_intents_v2
)

from src.orchestration.intent_router import (
    DialogueIntentRouter
)

from src.orchestration.exam_conversation_router_v3 import (
    ExamConversationRouterV3
)

protected_paths = [
    Path("src/safety/multilingual_emergency.py"),
    Path("src/ivr/intent_safety.py"),
    Path("src/ivr/intent_safety_v2.py"),
    Path("src/orchestration/intent_router.py"),
    Path("src/orchestration/dialogue_manager.py"),
    Path("src/orchestration/exam_conversation_router_v3.py"),
    Path("models/multi_intent_augmented.joblib"),
    Path("models/multi_intent_svm_candidate.joblib"),
]

protected = {
    path: hashlib.sha256(
        path.read_bytes()
    ).hexdigest()
    for path in protected_paths
}

failures = []

def check(name, condition):

    success = bool(condition)

    print(
        "OK" if success else "ECART",
        "|", name
    )

    if not success:
        failures.append(name)


print("\n=== TEST 1 : URGENCE DETECTEE UNIQUEMENT PAR ML ===")

text = "Something is seriously wrong."

detector = detect_multilingual_emergency(text)

print("Detecteur independant :", detector)

assert not detector["emergency_detected"]

secured = secure_intents_v2(
    text,
    ["emergency", "book_appointment"]
)

print("Intent Safety :", secured)

router = DialogueIntentRouter()

simulated_prediction = {
    "text": text,
    "raw_intents": [
        "emergency",
        "book_appointment"
    ],
    **secured
}

with patch.object(
    router.classifier,
    "predict",
    return_value=simulated_prediction
):

    result = router.route(text)

print("Resultat routeur :", result)

print(
    "Etat du dialogue :",
    router.dialogue.state.stage
)

check(
    "Statut urgence",
    result.get("status") == "emergency_handoff"
)

check(
    "Etat persistant apres urgence ML",
    router.dialogue.state.stage
    == "human_transfer_required"
)

check(
    "Aucune confirmation active",
    router.dialogue.state.confirmed is False
)

followup = router.route(
    "I want to book a brain MRI appointment."
)

print("Tour suivant :", followup)

check(
    "Blocage administratif au tour suivant",
    router.dialogue.state.stage
    == "human_transfer_required"
    and followup.get("status") in {
        "human_handoff",
        "emergency_handoff",
        "human_handoff_requested",
    }
)


print("\n=== TEST 2 : ROUTEUR V3 MULTILINGUE ===")

router_v3 = ExamConversationRouterV3()

dialogue = router_v3.router.dialogue

cases = [

    (
        "Urgence anglaise pendant confirmation",
        "My mother can barely breathe."
    ),

    (
        "Urgence francaise pendant confirmation",
        "Mon mari a perdu connaissance."
    ),

    (
        "Urgence tunisienne pendant confirmation",
        "Baba ma3adech ynajem yetnaffes."
    ),

]

for name, emergency_text in cases:

    print("\n---", name, "---")

    dialogue.reset()
    router_v3.clarifier.pending_request = None

    dialogue.set_exam(
        "Test appointment",
        {
            "status": "matched",
            "exam": {
                "id": "TEST_ONLY"
            },
            "laterality": None,
        }
    )

    assert dialogue.state.stage == "waiting_confirmation"

    result = router_v3.process(
        emergency_text
    )

    print("Resultat :", result)

    check(
        name + " : statut",
        result.get("status") == "emergency_handoff"
    )

    check(
        name + " : etat persistant",
        dialogue.state.stage
        == "human_transfer_required"
    )

    check(
        name + " : examen efface",
        not dialogue.state.exam
    )

    check(
        name + " : reservation bloquee",
        result.get("booking_authorized") is False
    )

    followup = router_v3.process(
        "Yes, I confirm."
    )

    print("Confirmation suivante :", followup)

    check(
        name + " : confirmation interdite",
        followup.get("status") == "human_handoff"
        and followup.get("booking_authorized") is False
        and dialogue.state.confirmed is False
    )


print("\n=== TEST 3 : URGENCE PENDANT CLARIFICATION ===")

dialogue.reset()

router_v3.clarifier.start(
    "I want a knee MRI."
)

result = router_v3.process(
    "My sister is gasping for air."
)

print("Resultat :", result)

check(
    "Urgence prioritaire sur lateralite",
    result.get("status") == "emergency_handoff"
)

check(
    "Clarification annulee",
    router_v3.clarifier.pending_request is None
)

check(
    "Etat de transfert persistant",
    dialogue.state.stage == "human_transfer_required"
)


print("\n=== TEST 4 : DEMANDE HUMAINE ===")

dialogue.reset()
router_v3.clarifier.pending_request = None

result = router_v3.process(
    "I want to speak to a human."
)

print("Resultat :", result)

check(
    "Transfert humain demande",
    result.get("status") == "human_handoff_requested"
)

followup = router_v3.process(
    "I want to book a brain MRI."
)

print("Tour suivant :", followup)

check(
    "Transfert humain persistant",
    followup.get("status") == "human_handoff"
    and followup.get("booking_authorized") is False
)


print("\n=== TEST 5 : INTEGRITE DES FICHIERS ===")

for path, expected_hash in protected.items():

    check(
        str(path),
        hashlib.sha256(
            path.read_bytes()
        ).hexdigest() == expected_hash
    )


print("\n=== BILAN INTEGRATION SECURITE ===")

print("Nombre d'ecarts :", len(failures))

for failure in failures:
    print("A CORRIGER :", failure)

print("AUCUN MODELE MODIFIE.")
print("AUCUN ROUTEUR MODIFIE.")
print("AUCUNE RESERVATION EFFECTUEE.")
print("AUCUN TEST VOCAL EFFECTUE.")
