import hashlib
from pathlib import Path

from src.orchestration.exam_conversation_router_v3 import (
    ExamConversationRouterV3
)

db = Path("data/appointments/appointments.db")

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

protected = {
    p: digest(p)
    for p in Path("src").rglob("*.py")
}

db_before = digest(db)

router = ExamConversationRouterV3(multilingual=True)

dialogue = router.router.dialogue

results = []


def reset():

    dialogue.reset()
    router.clarifier.pending_request = None


def turn(text):

    result = router.process(text)

    assert result.get("booking_authorized") is False

    print("Patient :", text)
    print("Status :", result.get("status"))
    print("Raison :", result.get("reason"))
    print("Etat :", dialogue.state.stage)
    print("Examen :", dialogue.state.exam)
    print("Intentions :", dialogue.state.pending_intents)
    print("Taches :", dialogue.state.pending_tasks)
    print("Clarification :", router.clarifier.pending_request)
    print()

    return result


def faq_tasks():

    return [
        task for task in dialogue.state.pending_tasks
        if task["intent"] == "ask_information"
    ]


def brain():

    result = turn(
        "I want to book a brain MRI appointment."
    )

    assert result["status"] == "waiting_confirmation"


def check(name, scenario):

    reset()

    print("\n" + "=" * 70)
    print(name)
    print("=" * 70)

    try:

        scenario()

        results.append((name, True, ""))

        print("RESULTAT : OK")

    except Exception as error:

        results.append((name, False, repr(error)))

        print("RESULTAT : ECHEC")
        print("DETAIL :", repr(error))


# 1. Multiple FAQ questions

def multiple_faq():

    brain()

    turn("What are your opening hours?")
    turn("Where is your clinic located?")

    assert len(faq_tasks()) == 2
    assert dialogue.state.exam["exam_id"] == "EX002"

    result = turn("Yes I confirm")

    assert result["status"] == "exam_confirmed"
    assert len(faq_tasks()) == 2


# 2. Duplicate FAQ

def duplicate_faq():

    brain()

    turn("What are your opening hours?")
    turn("What are your opening hours?")

    assert len(faq_tasks()) == 1


# 3. FAQ during laterality clarification

def faq_laterality():

    result = turn(
        "I want to book a knee MRI tomorrow."
    )

    assert result["status"] == "waiting_laterality"

    original = router.clarifier.pending_request

    result = turn("What are your opening hours?")

    assert result["status"] == "faq_pending"
    assert router.clarifier.pending_request == original

    result = turn("Limin")

    assert result["status"] == "waiting_confirmation"
    assert dialogue.state.exam["exam_id"] == "EX011"
    assert "tomorrow" in dialogue.state.normalized_request.lower()
    assert len(faq_tasks()) == 1


# 4. Reject examination while retaining FAQ

def reject_with_faq():

    brain()

    turn("What are your opening hours?")

    result = turn("No")

    assert result["status"] == "exam_rejected"
    assert not dialogue.state.exam
    assert not dialogue.state.confirmed
    assert "book_appointment" not in dialogue.state.pending_intents
    assert len(faq_tasks()) == 1


# 5. New booking after rejection with pending FAQ

def restart_with_faq():

    reject_with_faq()

    result = turn(
        "I want to book an MRI of my right knee."
    )

    assert result["status"] == "waiting_confirmation"
    assert dialogue.state.exam["exam_id"] == "EX011"
    assert len(faq_tasks()) == 1


# 6. Emergency with several pending tasks

def emergency_multiple():

    brain()

    turn("What are your opening hours?")
    turn("Where is your clinic located?")

    result = turn("I cannot breathe.")

    assert result["status"] == "emergency_handoff"
    assert dialogue.state.stage == "human_transfer_required"
    assert not dialogue.state.pending_tasks
    assert not dialogue.state.pending_intents
    assert not dialogue.state.exam
    assert not dialogue.state.confirmed

    result = turn("Yes I confirm")

    assert result["status"] == "human_handoff"


# 7. Administrative interruption

def administrative_interruption():

    brain()

    result = turn("Cancel my old appointment.")

    assert result["status"] == "needs_clarification"
    assert dialogue.state.exam["exam_id"] == "EX002"
    assert not dialogue.state.confirmed


# 8. Session isolation

def session_isolation():

    from src.orchestration.dialogue_manager import (
        DialogueManager
    )

    brain()

    second = DialogueManager()

    assert second.state.stage == "waiting_request"
    assert not second.state.exam
    assert not second.state.pending_tasks
    assert not second.state.pending_intents

    second.require_human_transfer("human_request")

    assert dialogue.state.stage == "waiting_confirmation"
    assert dialogue.state.exam["exam_id"] == "EX002"


check("01 - FAQ successives", multiple_faq)
check("02 - FAQ dupliquee", duplicate_faq)
check("03 - FAQ pendant lateralite", faq_laterality)
check("04 - Refus avec FAQ", reject_with_faq)
check("05 - Nouvelle demande avec FAQ", restart_with_faq)
check("06 - Urgence multi-intent", emergency_multiple)
check("07 - Interruption administrative", administrative_interruption)
check("08 - Isolation des etats", session_isolation)

print("\n" + "=" * 70)
print("BILAN COMPLEMENTAIRE")
print("=" * 70)

success = sum(ok for _, ok, _ in results)

for name, ok, error in results:

    print(name, ":", "OK" if ok else "ECHEC")

    if error:
        print("  ", error)

print("Tests reussis :", success, "/", len(results))
print("Ecarts :", len(results) - success)

assert digest(db) == db_before

for path, before in protected.items():

    assert digest(path) == before, (
        "Source modifiee : " + str(path)
    )

print("BASE SQLITE INCHANGEE.")
print("MODULES SOURCES INCHANGES.")
print("AUCUNE RESERVATION EFFECTUEE.")
print("AUCUN TEST VOCAL EFFECTUE.")

raise SystemExit(0 if success == len(results) else 1)

