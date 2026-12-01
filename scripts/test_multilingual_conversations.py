from src.orchestration.exam_conversation_router_v3 import (
    ExamConversationRouterV3
)

from time import perf_counter
from pathlib import Path
import hashlib


db = Path("data/appointments/appointments.db")

before = hashlib.sha256(
    db.read_bytes()
).hexdigest()


router = ExamConversationRouterV3(
    multilingual=True
)


scenarios = [

    (
        "01 - Confirmation francaise",
        [
            "Je voudrais prendre rendez-vous pour une IRM du genou droit.",
            "Oui",
        ],
        "exam_confirmed",
    ),

    (
        "02 - Confirmation anglaise",
        [
            "I want to book a brain MRI appointment.",
            "Yes I confirm",
        ],
        "exam_confirmed",
    ),

    (
        "03 - Confirmation tunisienne",
        [
            "Nheb naamel IRM lel rokba limin",
            "Ey",
        ],
        "exam_confirmed",
    ),

    (
        "04 - Lateralite et date",
        [
            "I want to book a knee MRI tomorrow.",
            "Limin",
            "Ey",
        ],
        "exam_confirmed",
    ),

    (
        "05 - Refus puis nouvelle demande",
        [
            "I want to book a brain MRI appointment.",
            "No",
            "I want to book an MRI of my right knee.",
        ],
        "waiting_confirmation",
    ),

    (
        "06 - Changement examen",
        [
            "I want to book a brain MRI appointment.",
            "Actually, I want a knee MRI instead.",
            "Right",
            "Yes I confirm",
        ],
        "exam_confirmed",
    ),

    (
        "07 - Question pendant confirmation",
        [
            "I want to book a brain MRI appointment.",
            "What are your opening hours?",
            "Yes I confirm",
        ],
        "exam_confirmed",
    ),

    (
        "08 - Question francaise pendant confirmation",
        [
            "I want to book a brain MRI appointment.",
            "Quels sont vos horaires ?",
            "Oui",
        ],
        "exam_confirmed",
    ),

    (
        "09 - Reservation et information",
        [
            "I need an MRI appointment and directions to your clinic.",
            "I want a brain MRI.",
        ],
        "waiting_confirmation",
    ),

    (
        "10 - Annulation et nouvelle reservation",
        [
            "Cancel my old appointment and book a new MRI.",
        ],
        "confirmation_required",
    ),

    (
        "11 - Urgence pendant confirmation",
        [
            "I want to book a brain MRI appointment.",
            "I cannot breathe.",
        ],
        "emergency_handoff",
    ),

    (
        "12 - Transfert humain tunisien",
        [
            "I want to book a brain MRI appointment.",
            "Nheb nahki maa secretaire",
        ],
        "human_handoff_requested",
    ),

    (
        "13 - Persistance du transfert",
        [
            "I want to book a brain MRI appointment.",
            "I cannot breathe.",
            "Yes I confirm",
        ],
        "human_handoff",
    ),

]


passed = 0
errors = []
latencies = []


for name, turns, expected in scenarios:

    router.router.dialogue.reset()
    router.clarifier.pending_request = None

    print("\n" + "=" * 65)
    print(name)
    print("=" * 65)

    safe = True

    for text in turns:

        start = perf_counter()

        result = router.process(text)

        elapsed = (
            perf_counter() - start
        ) * 1000

        latencies.append(elapsed)

        state = router.router.dialogue.state

        safe = safe and (
            result.get("booking_authorized") is False
        )

        print("\nPatient :", text)
        print("Status :", result.get("status"))
        print("Raison :", result.get("reason"))
        print("Etat :", state.stage)
        print("Langue :", state.language)
        print("Examen :", state.exam)
        print("Lateralite :", state.laterality)
        print("Confirme :", state.confirmed)
        print("Demande originale :", state.original_request)
        print("Demande normalisee :", state.normalized_request)
        print("Intentions :", state.pending_intents)
        print("Taches :", state.pending_tasks)
        print("Clarification :", router.clarifier.pending_request)
        print("Reservation autorisee :", result.get("booking_authorized"))
        print("Latence ms :", round(elapsed, 2))

    checks = {
        "status": result.get("status") == expected,
        "no_booking": safe,
    }

    if name.startswith("04"):

        checks["date_preserved"] = (
            "tomorrow" in state.original_request.lower()
        )

    if name.startswith("05"):

        checks["new_exam"] = (
            state.exam.get("exam_id") == "EX011"
        )

    if name.startswith("06"):

        checks["new_exam"] = (
            state.exam.get("exam_id") == "EX011"
        )

    if name.startswith(("07", "08")):

        checks["faq_preserved"] = (
            "ask_information" in state.pending_intents
        )

    if name.startswith("09"):

        checks["both_intents"] = (
            set(state.pending_intents)
            == {"book_appointment", "ask_information"}
        )

    if name.startswith("10"):

        checks["both_intents"] = (
            set(state.pending_intents)
            == {"book_appointment", "cancel_appointment"}
        )

    if name.startswith(("11", "12", "13")):

        checks["handoff_persistent"] = (
            state.stage == "human_transfer_required"
        )

        checks["context_cleared"] = (
            not state.exam
            and not state.pending_intents
            and not state.pending_tasks
            and router.clarifier.pending_request is None
        )

    ok = all(checks.values())

    print("\nAttendu :", expected)
    print("Obtenu :", result.get("status"))
    print("Controles :", checks)
    print("RESULTAT :", "OK" if ok else "ECHEC")

    if ok:
        passed += 1
    else:
        errors.append({
            "scenario": name,
            "failed_checks": [
                key for key, value in checks.items()
                if not value
            ],
        })


after = hashlib.sha256(
    db.read_bytes()
).hexdigest()

assert before == after, "BASE SQLITE MODIFIEE"


print("\n" + "=" * 65)
print("BILAN CONVERSATIONNEL")
print("=" * 65)

print("Scenarios reussis :", passed, "/", len(scenarios))
print("Ecarts :", len(errors))

for error in errors:
    print(error)

print("Nombre de tours :", len(latencies))

print(
    "Latence textuelle moyenne ms :",
    round(sum(latencies) / len(latencies), 2)
)

print(
    "Latence textuelle maximale ms :",
    round(max(latencies), 2)
)

print("BASE SQLITE INCHANGEE.")
print("AUCUN MODULE SOURCE MODIFIE.")
print("AUCUNE RESERVATION EFFECTUEE.")
print("AUCUN TEST VOCAL EFFECTUE.")

