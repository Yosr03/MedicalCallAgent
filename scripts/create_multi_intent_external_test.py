import csv
from pathlib import Path

OUTPUT = Path("data/annotations/multi_intent_external_test.csv")
TRAIN = Path("data/annotations/multi_intent_pilot.csv")

LABELS = [
    "book_appointment",
    "cancel_appointment",
    "reschedule_appointment",
    "ask_information",
    "human_transfer",
    "emergency",
]

examples = [
    ("Could you find me an available slot for a brain MRI?", ["book_appointment"]),
    ("I need to arrange a mammography examination.", ["book_appointment"]),
    ("Is it possible to get an X-ray appointment next week?", ["book_appointment"]),
    ("Please help me schedule an abdominal ultrasound.", ["book_appointment"]),

    ("I no longer need my appointment, please cancel it.", ["cancel_appointment"]),
    ("Could you delete my reservation for Monday?", ["cancel_appointment"]),
    ("I would like to withdraw my booking.", ["cancel_appointment"]),

    ("Can we shift my appointment to next Tuesday?", ["reschedule_appointment"]),
    ("I need a different date for my MRI booking.", ["reschedule_appointment"]),
    ("Please move my examination to the afternoon.", ["reschedule_appointment"]),
    ("My appointment is too early, can we change it?", ["reschedule_appointment"]),

    ("Do you accept patients on Sundays?", ["ask_information"]),
    ("Is there any special preparation for a CT scan?", ["ask_information"]),
    ("Which identification papers are required?", ["ask_information"]),

    ("Let me talk directly to your staff.", ["human_transfer"]),
    ("I would prefer to speak to a real person.", ["human_transfer"]),

    ("My father is struggling to breathe.", ["emergency"]),
    ("There is a lot of blood and it will not stop.", ["emergency"]),
    ("My mother suddenly collapsed and is unresponsive.", ["emergency"]),

    ("I need a mammogram appointment and directions to your clinic.",
     ["book_appointment", "ask_information"]),
    ("Please change my appointment and explain the preparation.",
     ["reschedule_appointment", "ask_information"]),
    ("Cancel my scan and put me through to the receptionist.",
     ["cancel_appointment", "human_transfer"]),

    ("Please do not cancel my appointment.", []),
    ("I am only asking about MRI prices, not making a booking.",
     ["ask_information"]),
]

with TRAIN.open(encoding="utf-8-sig", newline="") as f:
    train_rows = list(csv.DictReader(f))

train_texts = {
    row["text"].casefold().strip()
    for row in train_rows
}

test_texts = [text.casefold().strip() for text, _ in examples]

overlap = train_texts.intersection(test_texts)

if overlap:
    raise SystemExit(f"Chevauchement detecte : {overlap}")

if len(test_texts) != len(set(test_texts)):
    raise SystemExit("Doublons dans le jeu de test.")

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["text"] + LABELS
    )
    writer.writeheader()

    for text, intents in examples:
        writer.writerow({
            "text": text,
            **{
                label: int(label in intents)
                for label in LABELS
            }
        })

print("=== JEU DE TEST MULTI-INTENTIONS ===")
print("Fichier :", OUTPUT)
print("Nombre de phrases :", len(examples))
print("Chevauchement exact avec entrainement :", len(overlap))
print("Doublons :", len(test_texts) - len(set(test_texts)))

print("\nRepartition des classes :")

for label in LABELS:
    count = sum(label in intents for _, intents in examples)
    print(label, ":", count)

print("\nJeu de test cree avec succes.")
