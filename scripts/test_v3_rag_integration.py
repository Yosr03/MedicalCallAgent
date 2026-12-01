
import hashlib

from pathlib import Path
from time import perf_counter

from src.orchestration.exam_conversation_router_v3 import (
    ExamConversationRouterV3
)

db = Path("data/appointments/appointments.db")

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

before = digest(db)

protected = {
    path: digest(path)
    for path in Path("src").rglob("*.py")
}

start = perf_counter()

router = ExamConversationRouterV3(
    multilingual=True,
    rag_enabled=True
)

print(
    "Initialization ms:",
    round((perf_counter() - start) * 1000, 3)
)

dialogue = router.router.dialogue

results = []
latencies = []


def reset():
    dialogue.reset()
    router.clarifier.pending_request = None


def turn(text):

    start = perf_counter()

    result = router.process(text)

    elapsed = (
        perf_counter() - start
    ) * 1000

    latencies.append(elapsed)

    print("Patient:", text)
    print("Status:", result.get("status"))
    print("Reason:", result.get("reason"))
    print("FAQ:", result.get("faq_results"))
    print("Stage:", dialogue.state.stage)
    print("Tasks:", dialogue.state.pending_tasks)
    print("Latency ms:", round(elapsed, 3))

    assert result.get("booking_authorized") is False

    assert result.get(
        "automatic_action_allowed", False
    ) is False

    return result


def expect_faq(result, source):

    assert result["status"] == "faq_answered"

    answers = result.get("faq_results", [])

    assert len(answers) == 1
    assert answers[0]["source"] == source
    assert answers[0]["answer"]
    assert answers[0]["answer_language"] == "fr"


def check(name, scenario):

    reset()

    print("\n" + "=" * 70)
    print(name)
    print("=" * 70)

    try:

        scenario()
        results.append((name, True, ""))
        print("RESULT: OK")

    except Exception as error:

        results.append((name, False, repr(error)))
        print("RESULT: FAIL", repr(error))


def english_faq():

    result = turn("What are your opening hours?")

    expect_faq(result, "FAQ001")

    assert not dialogue.state.pending_tasks
    assert not dialogue.state.pending_intents


def french_faq():

    result = turn("Quels sont vos horaires ?")

    expect_faq(result, "FAQ001")


def arabizi_faq():

    result = turn("Wa9tech te7lou ?")

    expect_faq(result, "FAQ001")


def successive_faq():

    expect_faq(
        turn("What are your opening hours?"),
        "FAQ001"
    )

    expect_faq(
        turn("Where is your clinic located?"),
        "FAQ002"
    )

    assert not dialogue.state.pending_tasks


def faq_confirmation():

    result = turn(
        "I want to book a brain MRI appointment."
    )

    assert result["status"] == "waiting_confirmation"

    expect_faq(
        turn("What are your opening hours?"),
        "FAQ001"
    )

    assert dialogue.state.stage == "waiting_confirmation"
    assert dialogue.state.exam["exam_id"] == "EX002"

    assert dialogue.state.pending_intents == [
        "book_appointment"
    ]

    result = turn("Yes I confirm")

    assert result["status"] == "exam_confirmed"


def faq_laterality():

    result = turn(
        "I want to book a knee MRI tomorrow."
    )

    assert result["status"] == "waiting_laterality"

    pending = router.clarifier.pending_request

    expect_faq(
        turn("What are your opening hours?"),
        "FAQ001"
    )

    assert router.clarifier.pending_request == pending

    result = turn("Right")

    assert result["status"] == "waiting_confirmation"
    assert dialogue.state.exam["exam_id"] == "EX011"

    assert "tomorrow" in (
        dialogue.state.normalized_request.lower()
    )


def faq_then_booking():

    expect_faq(
        turn("What are your opening hours?"),
        "FAQ001"
    )

    result = turn(
        "I want to book a brain MRI appointment."
    )

    assert result["status"] == "waiting_confirmation"


def mixed_request():

    result = turn(
        "I need an MRI appointment and directions "
        "to your clinic."
    )

    assert result["status"] == "needs_clarification"

    assert set(dialogue.state.pending_intents) == {
        "book_appointment",
        "ask_information",
    }

    assert all(
        item.get("answer") is None
        for item in result.get("faq_results", [])
    )


def emergency_after_faq():

    expect_faq(
        turn("What are your opening hours?"),
        "FAQ001"
    )

    result = turn("I cannot breathe.")

    assert result["status"] == "emergency_handoff"
    assert not dialogue.state.pending_tasks

    result = turn("What are your opening hours?")

    assert result["status"] == "human_handoff"
    assert not result.get("faq_results")


def direct_medical_task():

    router._append_faq(
        "Can I undergo an MRI while pregnant?",
        "en"
    )

    result = router.faq_handler.process(
        router,
        {"status": "faq_pending"}
    )

    assert result["status"] == "human_handoff_requested"

    assert dialogue.state.stage == "human_transfer_required"
    assert not dialogue.state.pending_tasks

    assert result["faq_results"][0]["reason"] == (
        "medical_question"
    )


def direct_availability_task():

    router._append_faq(
        "Is a CT scan available tomorrow?",
        "en"
    )

    result = router.faq_handler.process(
        router,
        {"status": "faq_pending"}
    )

    assert result["status"] == "availability_required"

    assert result["faq_results"][0]["answer"] is None

    assert dialogue.state.pending_tasks[0]["route"] == (
        "availability_flow"
    )


def direct_unsupported_task():

    router._append_faq(
        "How much does a brain MRI cost?",
        "en"
    )

    result = router.faq_handler.process(
        router,
        {"status": "faq_pending"}
    )

    assert result["status"] == "human_handoff_requested"
    assert not dialogue.state.pending_tasks


check("01 - English FAQ", english_faq)
check("02 - French FAQ", french_faq)
check("03 - Arabizi FAQ", arabizi_faq)
check("04 - Successive FAQ", successive_faq)
check("05 - FAQ during confirmation", faq_confirmation)
check("06 - FAQ during laterality", faq_laterality)
check("07 - FAQ then booking", faq_then_booking)
check("08 - Mixed request", mixed_request)
check("09 - Emergency and persistent handoff", emergency_after_faq)
check("10 - Medical task handler", direct_medical_task)
check("11 - Availability task handler", direct_availability_task)
check("12 - Unsupported task handler", direct_unsupported_task)

passed = sum(ok for _, ok, _ in results)

print("\n" + "=" * 70)
print("V3 RAG INTEGRATION REPORT")
print("=" * 70)

for name, ok, error in results:

    print("OK" if ok else "FAIL", name)

    if error:
        print(error)

print("Passed:", passed, "/", len(results))
print("Errors:", len(results) - passed)

print(
    "Mean textual latency ms:",
    round(sum(latencies) / len(latencies), 3)
)

print(
    "Max textual latency ms:",
    round(max(latencies), 3)
)

assert digest(db) == before

assert all(
    digest(path) == value
    for path, value in protected.items()
)

print("SOURCE FILES UNCHANGED DURING TEST.")
print("SQLITE UNCHANGED.")
print("NO APPOINTMENT CREATED.")
print("NO VOICE TEST PERFORMED.")

raise SystemExit(
    0 if passed == len(results) else 1
)
