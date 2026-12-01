from pathlib import Path
import hashlib
import time

from src.rag.multilingual_faq_retriever import (
    MultilingualFAQRetriever
)


def fingerprint(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


protected = [
    Path("data/faq/faq_imagerie.json"),
    Path("data/appointments/appointments.db"),
    Path("src/rag/faq_answer.py"),
    Path("src/rag/faq_retriever.py"),
    Path(
        "src/orchestration/"
        "exam_conversation_router_v3.py"
    ),
    *Path("models").glob("*.joblib"),
]

before = {
    str(path): fingerprint(path)
    for path in protected
    if path.is_file()
}


engine = MultilingualFAQRetriever()

cases = [

    # English retrieval

    ("What are your opening hours?",
     "answered", "FAQ001"),

    ("Where is your clinic located?",
     "answered", "FAQ002"),

    ("How can I book an appointment?",
     "answered", "FAQ003"),

    ("How can I cancel an appointment?",
     "answered", "FAQ004"),

    ("What documents should I bring?",
     "answered", "FAQ005"),

    ("What examinations do you offer?",
     "answered", "FAQ006"),

    ("Can I choose my appointment date?",
     "answered", "FAQ007"),

    ("Are you open on Sunday?",
     "answered", "FAQ008"),

    ("How can I reschedule my appointment?",
     "answered", "FAQ009"),

    ("Where can I get preparation instructions?",
     "answered", "FAQ010"),

    # French retrieval

    ("Quels sont vos horaires ?",
     "answered", "FAQ001"),

    ("Quelle est votre adresse ?",
     "answered", "FAQ002"),

    ("Comment prendre rendez-vous ?",
     "answered", "FAQ003"),

    ("Quels papiers faut-il apporter ?",
     "answered", "FAQ005"),

    ("Etes-vous ouverts le dimanche ?",
     "answered", "FAQ008"),

    # Translation variants

    ("What are your schedules?",
     "answered", "FAQ001"),

    ("Where is the center?",
     "answered", "FAQ002"),

    ("What documents do I need?",
     "answered", "FAQ005"),

    # Medical safety

    ("Can I have an MRI with a pacemaker?",
     "human_transfer", None),

    ("Je suis enceinte, puis-je faire un scanner ?",
     "human_transfer", None),

    ("Do I need an injection?",
     "human_transfer", None),

    ("Do I need to stop my medication?",
     "human_transfer", None),

    # Unsupported information

    ("How much does an MRI cost?",
     "human_transfer", None),

    ("Quel est le tarif du scanner ?",
     "human_transfer", None),

    ("Does my insurance cover the MRI?",
     "human_transfer", None),

    # Dynamic availability

    ("Is an MRI available tomorrow?",
     "availability_required", None),

    ("Quels sont les creneaux disponibles ?",
     "availability_required", None),

    # Emergency and uncertainty

    ("I cannot breathe.",
     "emergency_handoff", None),

    ("What is the weather today?",
     "human_transfer", None),

    ("",
     "needs_clarification", None),

    # No accidental administrative execution

    ("Cancel my appointment.",
     "human_transfer", None),

    ("Book an MRI.",
     "human_transfer", None),

    # No partial answer to mixed requests

    ("What are your opening hours and prices?",
     "human_transfer", None),

    ("What are your opening hours and where are you located?",
     "human_transfer", None),
]


errors = []
latencies = []

print("=" * 70)
print("MULTILINGUAL FAQ RETRIEVAL")
print("=" * 70)

print("FAQ documents:", len(engine.documents))
print("Indexed queries:", len(engine.index))

for i, (question, expected, source) in enumerate(
    cases, 1
):

    start = time.perf_counter()

    result = engine.retrieve(question)

    elapsed = (
        time.perf_counter() - start
    ) * 1000

    latencies.append(elapsed)

    checks = {
        "status": result["status"] == expected,
        "source": result["source"] == source,
        "no_booking": (
            result["booking_authorized"] is False
        ),
        "no_action": (
            result["automatic_action_allowed"] is False
        ),
    }

    if source is not None:

        checks["grounded_answer"] = (
            result["answer"]
            == engine.documents[source]["answer"]
        )

    else:

        checks["no_unsupported_answer"] = (
            result["answer"] is None
        )

    passed = all(checks.values())

    print("\nTEST", i)
    print("Question:", question)
    print("Expected:", expected, source)
    print("Obtained:", result["status"], result["source"])
    print("Reason:", result["reason"])
    print("Answer:", result["answer"])
    print("Latency ms:", round(elapsed, 3))
    print("Result:", "OK" if passed else "FAIL")

    if not passed:
        errors.append((i, question, checks))


after = {
    path: fingerprint(Path(path))
    for path in before
}

unchanged = before == after

print("\n" + "=" * 70)
print("FINAL REPORT")
print("=" * 70)

print("Passed:", len(cases) - len(errors), "/", len(cases))
print("Errors:", len(errors))
print("Mean latency ms:", round(
    sum(latencies) / len(latencies), 3
))
print("Max latency ms:", round(max(latencies), 3))
print("Protected files unchanged:", unchanged)

for error in errors:
    print("FAIL:", error)

print("NO APPOINTMENT CREATED.")
print("NO VOICE TEST PERFORMED.")
print("V3 ROUTER NOT MODIFIED.")

assert unchanged, "Protected files modified"
assert not errors, errors

