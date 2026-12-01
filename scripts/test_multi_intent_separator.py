from statistics import mean

from src.orchestration.multi_intent_separator import (
    MultiIntentSeparator
)

separator = MultiIntentSeparator()

B = "book_appointment"
I = "ask_information"
C = "cancel_appointment"
R = "reschedule_appointment"

cases = [

    # Booking + information

    (
        "Booking and opening hours",
        "I want to book a brain MRI tomorrow and know your opening hours.",
        [B, I], "separated", [B, I]
    ),
    (
        "Booking and directions",
        "I need an MRI appointment and directions to your clinic.",
        [B, I], "separated", [B, I]
    ),
    (
        "Booking and documents",
        "I want to book a brain MRI and know which documents to bring.",
        [B, I], "separated", [B, I]
    ),
    (
        "Information before booking",
        "What are your opening hours? I want to book a brain MRI.",
        [B, I], "separated", [I, B]
    ),
    (
        "Preserve laterality and date",
        "I want to book an MRI of my right knee tomorrow and know your opening hours.",
        [B, I], "separated", [B, I]
    ),
    (
        "French normalized request",
        "I'd like a cerebral MRI and know your schedule.",
        [B, I], "separated", [B, I]
    ),
    (
        "Arabizi normalized request",
        "I want to book an appointment for CT scan of the brain tomorrow, and I want to know your opening hours.",
        [B, I], "separated", [B, I]
    ),

    # Administrative composition

    (
        "Cancellation and new booking",
        "Cancel my old appointment and book a new brain MRI appointment.",
        [C, B], "separated", [C, B]
    ),
    (
        "Rescheduling and information",
        "Reschedule my appointment and tell me your opening hours.",
        [R, I], "separated", [R, I]
    ),
    (
        "Three tasks",
        "Cancel my old appointment and book a new MRI appointment and tell me your opening hours.",
        [C, B, I], "separated", [C, B, I]
    ),

    # Multiple FAQ questions

    (
        "Two FAQ questions",
        "What are your opening hours and where is your clinic?",
        [I], "separated", [I, I]
    ),
    (
        "Documents and directions",
        "What documents should I bring? Where is your clinic?",
        [I], "separated", [I, I]
    ),
    (
        "Availability is information",
        "Is a CT scan available tomorrow?",
        [I], "separated", [I]
    ),

    # Safety

    (
        "Emergency priority",
        "Book an MRI appointment and I cannot breathe.",
        [B], "emergency_handoff", []
    ),
    (
        "Human priority",
        "Book an MRI appointment and I want to speak to a human.",
        [B], "human_handoff_requested", []
    ),
    (
        "Medical question",
        "Book an MRI appointment and can I do it while pregnant?",
        [B, I], "human_handoff_requested", []
    ),
    (
        "Medical contrast question",
        "Book a CT scan and is contrast dangerous?",
        [B, I], "human_handoff_requested", []
    ),
    (
        "Negated cancellation",
        "Do not cancel my appointment and book an MRI.",
        [B, C], "needs_clarification", []
    ),
    (
        "Hypothetical cancellation",
        "What happens if I cancel my appointment and book an MRI?",
        [B, C], "needs_clarification", []
    ),
    (
        "Conflicting laterality",
        "Book an MRI of my right and left knee.",
        [B], "needs_clarification", []
    ),
    (
        "Two bookings",
        "Book a brain MRI and book a knee MRI.",
        [B], "needs_clarification", []
    ),
    (
        "Missing information segment",
        "Book a brain MRI appointment.",
        [B, I], "needs_clarification", []
    ),
    (
        "Unknown segment",
        "Book a brain MRI and something else.",
        [B, I], "needs_clarification", []
    ),
    (
        "Unexpected intent",
        "Cancel my appointment and tell me your opening hours.",
        [B, I], "needs_clarification", []
    ),
    (
        "Empty request",
        "", [B], "needs_clarification", []
    ),
]

errors = []
latencies = []

for name, text, expected, status, intents in cases:

    result = separator.separate(text, expected)

    observed = [
        task["intent"]
        for task in result["tasks"]
    ]

    ok = (
        result["status"] == status
        and observed == intents
        and result["booking_authorized"] is False
        and result["automatic_action_allowed"] is False
    )

    latencies.append(result["latency_ms"])

    print("\nCASE:", name)
    print("INPUT:", text)
    print("STATUS:", result["status"])
    print("REASON:", result["reason"])
    print("TASKS:", result["tasks"])
    print("RESULT:", "OK" if ok else "FAIL")

    if not ok:
        errors.append(name)

# Entity and temporal preservation

result = separator.separate(
    "I want to book an MRI of my right knee tomorrow and know your opening hours.",
    [B, I]
)

preserved = (
    result["status"] == "separated"
    and "right knee tomorrow" in result["tasks"][0]["request"]
    and "opening hours" not in result["tasks"][0]["request"]
    and "MRI" not in result["tasks"][1]["request"]
)

if not preserved:
    errors.append("Entity and date preservation")

print("\nENTITY AND DATE PRESERVATION:",
      "OK" if preserved else "FAIL")

total = len(cases) + 1

print("\n" + "=" * 70)
print("MULTI-INTENT SEPARATOR REPORT")
print("=" * 70)
print("Passed:", total - len(errors), "/", total)
print("Errors:", len(errors))
print("Failed cases:", errors)
print("Mean latency ms:", round(mean(latencies), 3))
print("Max latency ms:", round(max(latencies), 3))
print("NO APPOINTMENT CREATED.")
print("NO VOICE TEST PERFORMED.")

raise SystemExit(1 if errors else 0)
