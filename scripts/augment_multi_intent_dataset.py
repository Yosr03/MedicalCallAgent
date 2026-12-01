import csv
from pathlib import Path

SOURCE = Path("data/annotations/multi_intent_pilot.csv")
OUTPUT = Path("data/annotations/multi_intent_augmented.csv")
TEST = Path("data/annotations/multi_intent_external_test.csv")

LABELS = [
    "book_appointment",
    "cancel_appointment",
    "reschedule_appointment",
    "ask_information",
    "human_transfer",
    "emergency",
]

additional = [
    ("Could you help me arrange a radiology appointment?", ["book_appointment"]),
    ("I would like to reserve a slot for a mammogram.", ["book_appointment"]),
    ("I need to get a brain scan scheduled.", ["book_appointment"]),
    ("Can I make a booking for an abdominal ultrasound?", ["book_appointment"]),

    ("I need to call off my MRI appointment.", ["cancel_appointment"]),
    ("Please remove my reservation from the calendar.", ["cancel_appointment"]),
    ("I won't be attending my scan, please cancel it.", ["cancel_appointment"]),
    ("Can you delete the appointment I made yesterday?", ["cancel_appointment"]),
    ("I wish to withdraw my appointment request.", ["cancel_appointment"]),

    ("Could you shift my MRI to a later date?", ["reschedule_appointment"]),
    ("I need to move my appointment to next month.", ["reschedule_appointment"]),
    ("Can we rearrange my scan for Thursday?", ["reschedule_appointment"]),
    ("Please change the time of my examination.", ["reschedule_appointment"]),
    ("I need another date for my ultrasound.", ["reschedule_appointment"]),
    ("Is it possible to postpone my radiology appointment?", ["reschedule_appointment"]),

    ("What paperwork is necessary for my examination?", ["ask_information"]),
    ("Can you explain how to prepare for a mammogram?", ["ask_information"]),
    ("Do you operate during public holidays?", ["ask_information"]),
    ("Could you provide the clinic's location?", ["ask_information"]),
    ("Is fasting required before an ultrasound?", ["ask_information"]),
    ("What is the cost of a CT scan?", ["ask_information"]),
    ("Do you accept health insurance?", ["ask_information"]),

    ("Can I speak directly to your medical staff?", ["human_transfer"]),
    ("I would rather talk to a real employee.", ["human_transfer"]),
    ("Please put me through to reception.", ["human_transfer"]),

    ("My brother is having trouble breathing.", ["emergency"]),
    ("There is uncontrollable bleeding.", ["emergency"]),
    ("My father suddenly became unconscious.", ["emergency"]),

    ("I need to reschedule my MRI and ask about fasting.",
     ["reschedule_appointment", "ask_information"]),
    ("Please cancel my booking and connect me to reception.",
     ["cancel_appointment", "human_transfer"]),
]

with SOURCE.open(encoding="utf-8-sig", newline="") as f:
    original = list(csv.DictReader(f))

with TEST.open(encoding="utf-8-sig", newline="") as f:
    test_rows = list(csv.DictReader(f))

test_texts = {
    row["text"].casefold().strip()
    for row in test_rows
}

rows = list(original)

for text, intents in additional:
    rows.append({
        "text": text,
        **{
            label: int(label in intents)
            for label in LABELS
        }
    })

normalized = [
    row["text"].casefold().strip()
    for row in rows
]

if len(normalized) != len(set(normalized)):
    raise SystemExit("Doublons detectes dans l'entrainement.")

overlap = set(normalized).intersection(test_texts)

if overlap:
    raise SystemExit(f"Chevauchement avec le test : {overlap}")

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["text"] + LABELS
    )
    writer.writeheader()
    writer.writerows(rows)

print("=== DATASET MULTI-INTENTIONS ENRICHI ===")
print("Phrases initiales :", len(original))
print("Phrases ajoutees :", len(additional))
print("Total :", len(rows))
print("Chevauchement exact avec le test :", len(overlap))

print("\nRepartition des intentions :")

for label in LABELS:
    count = sum(int(row[label]) for row in rows)
    print(label, ":", count)

print("\nFichier :", OUTPUT)
