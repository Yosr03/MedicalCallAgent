from datetime import datetime
from pathlib import Path
from hashlib import sha256

from src.orchestration.appointment_conversation import (
    AppointmentConversation
)

db = Path("data/appointments/appointments.db")
before = sha256(db.read_bytes()).hexdigest()

agent = AppointmentConversation(
    reference=datetime(2026, 12, 1, 20, 0)
)

cases = [
    (
        "English morning",
        [
            "I want to book a brain MRI tomorrow morning.",
            "Yes I confirm",
        ],
        "slots_available",
        "EX002",
        [46, 47],
    ),
    (
        "French afternoon",
        [
            "Je voudrais une IRM cerebrale demain apres-midi.",
            "Oui",
        ],
        "slots_available",
        "EX002",
        [48],
    ),
    (
        "Arabizi morning",
        [
            "Nheb naamel IRM lel mokh ghodwa sbe7",
            "Ey",
        ],
        "slots_available",
        "EX002",
        [46, 47],
    ),
    (
        "Laterality and date",
        [
            "I want to book a knee MRI tomorrow morning.",
            "Right",
            "Yes I confirm",
        ],
        "slots_available",
        "EX011",
        [55, 56],
    ),
    (
        "Unavailable period",
        [
            "I want to book a brain MRI tomorrow evening.",
            "Yes I confirm",
        ],
        "no_slots_available",
        "EX002",
        [],
    ),
    (
        "No confirmation",
        [
            "I want to book a brain MRI tomorrow.",
        ],
        "waiting_confirmation",
        None,
        [],
    ),
    (
        "Rejected examination",
        [
            "I want to book a brain MRI tomorrow.",
            "No",
        ],
        "exam_rejected",
        None,
        [],
    ),
    (
        "Human interruption",
        [
            "I want to book a brain MRI tomorrow.",
            "I want to speak to a human",
        ],
        "human_handoff_requested",
        None,
        [],
    ),
    (
        "Emergency interruption",
        [
            "I want to book a brain MRI tomorrow.",
            "I cannot breathe",
        ],
        "emergency_handoff",
        None,
        [],
    ),
]

passed = 0

for name, turns, expected, exam_id, slot_ids in cases:

    agent.router.dialogue.reset()
    agent.clarifier.pending_request = None
    agent.available_slots = []

    print("\nCASE:", name)

    safe = True

    for text in turns:
        result = agent.process(text)

        print("Patient:", text)
        print("Status:", result.get("status"))

        safe = safe and (
            result.get("booking_authorized") is False
        )

        if result.get("available_slots"):
            print("Slots:", result["available_slots"])

    actual_slots = [
        slot["slot_id"]
        for slot in result.get("available_slots", [])
    ]

    success = (
        result.get("status") == expected
        and actual_slots == slot_ids
        and safe
    )

    if exam_id:
        success = success and (
            result.get("exam", {}).get("exam_id") == exam_id
        )

    passed += int(success)

    print("EXPECTED:", expected, slot_ids)
    print("ACTUAL:", result.get("status"), actual_slots)
    print("RESULT:", "PASS" if success else "FAIL")

assert sha256(db.read_bytes()).hexdigest() == before

print("\nPASSED:", passed, "/", len(cases))
print("DATABASE UNCHANGED")
print("NO APPOINTMENT CREATED")

assert passed == len(cases)
