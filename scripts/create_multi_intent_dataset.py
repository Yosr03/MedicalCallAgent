import csv
from pathlib import Path

OUTPUT = Path("data/annotations/multi_intent_pilot.csv")

LABELS = [
    "book_appointment",
    "cancel_appointment",
    "reschedule_appointment",
    "ask_information",
    "human_transfer",
    "emergency",
]

examples = [
    ("I want to book an MRI appointment.", ["book_appointment"]),
    ("Can I schedule a knee MRI?", ["book_appointment"]),
    ("I need an appointment for a CT scan.", ["book_appointment"]),
    ("I would like to book an ultrasound.", ["book_appointment"]),
    ("Can you arrange a chest X-ray?", ["book_appointment"]),

    ("Please cancel my appointment.", ["cancel_appointment"]),
    ("I need to cancel my MRI booking.", ["cancel_appointment"]),
    ("Can you cancel my appointment tomorrow?", ["cancel_appointment"]),
    ("I would like to cancel my CT scan.", ["cancel_appointment"]),
    ("Please remove my existing booking.", ["cancel_appointment"]),

    ("I want to reschedule my appointment.", ["reschedule_appointment"]),
    ("Can I postpone my MRI?", ["reschedule_appointment"]),
    ("I need to change my appointment date.", ["reschedule_appointment"]),
    ("Can you move my CT scan to Friday?", ["reschedule_appointment"]),
    ("I would like another appointment time.", ["reschedule_appointment"]),

    ("What documents should I bring?", ["ask_information"]),
    ("What are your opening hours?", ["ask_information"]),
    ("Where is your imaging center?", ["ask_information"]),
    ("Do I need to fast before the scan?", ["ask_information"]),
    ("How should I prepare for an MRI?", ["ask_information"]),

    ("I want to speak with a human agent.", ["human_transfer"]),
    ("Can you transfer me to a secretary?", ["human_transfer"]),
    ("I need to talk to a receptionist.", ["human_transfer"]),
    ("Please connect me to an operator.", ["human_transfer"]),

    ("I cannot breathe.", ["emergency"]),
    ("I have severe chest pain.", ["emergency"]),
    ("I am bleeding heavily.", ["emergency"]),
    ("Someone has lost consciousness.", ["emergency"]),

    ("Book an MRI and tell me which documents to bring.",
     ["book_appointment", "ask_information"]),
    ("Cancel my appointment and tell me your opening hours.",
     ["cancel_appointment", "ask_information"]),
    ("Reschedule my scan and connect me to a secretary.",
     ["reschedule_appointment", "human_transfer"]),
    ("I need an ultrasound appointment and your address.",
     ["book_appointment", "ask_information"]),
    ("I cannot breathe and need an MRI.",
     ["book_appointment", "emergency"]),
    ("I have severe chest pain and want to speak to a person.",
     ["human_transfer", "emergency"]),

    ("I do not want to cancel my appointment.", []),
    ("I am not booking an appointment today.", []),
]

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

rows = []

for text, intents in examples:
    row = {"text": text}

    for label in LABELS:
        row[label] = int(label in intents)

    rows.append(row)

with OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["text"] + LABELS
    )
    writer.writeheader()
    writer.writerows(rows)

print("=== DATASET MULTI-INTENTIONS ===")
print("Fichier :", OUTPUT)
print("Nombre de phrases :", len(rows))
print("Nombre de classes :", len(LABELS))

print("\nRepartition des classes :")
for label in LABELS:
    count = sum(row[label] for row in rows)
    print(label, ":", count)

print("\nPhrases multi-label :",
      sum(sum(row[label] for label in LABELS) > 1 for row in rows))

print("Phrases sans intention :",
      sum(sum(row[label] for label in LABELS) == 0 for row in rows))

print("Doublons exacts :",
      len(rows) - len(set(row["text"].casefold() for row in rows)))
