import ast
import random
import re
from pathlib import Path
from collections import Counter

import pandas as pd

random.seed(42)

ROOT = Path("data/annotations")

LABELS = [
    "book_appointment",
    "cancel_appointment",
    "reschedule_appointment",
    "ask_information",
    "human_transfer",
    "emergency",
]

base = pd.read_csv(ROOT / "multi_intent_augmented.csv")
external = pd.read_csv(ROOT / "multi_intent_external_test.csv")

OUTPUT = ROOT / "multi_intent_enriched.csv"

def normalize(text):
    return re.sub(r"\W+", " ", text.casefold()).strip()

excluded = set(external["text"].map(normalize))

diagnostic = Path("scripts/diagnose_intent_probabilities.py")

if diagnostic.exists():
    tree = ast.parse(
        diagnostic.read_text(encoding="utf-8-sig")
    )

    for node in tree.body:
        if isinstance(node, ast.Assign):
            if any(
                isinstance(t, ast.Name) and t.id == "cases"
                for t in node.targets
            ):
                for text, _ in ast.literal_eval(node.value):
                    excluded.add(normalize(text))

rows = base.to_dict("records")
seen = set(base["text"].map(normalize))

def add(text, intents):
    text = text.strip()
    key = normalize(text)

    if not key or key in seen or key in excluded:
        return

    seen.add(key)

    rows.append({
        "text": text,
        **{
            label: int(label in intents)
            for label in LABELS
        }
    })

exams = [
    "brain MRI",
    "knee MRI",
    "shoulder MRI",
    "abdominal ultrasound",
    "chest X-ray",
    "CT scan",
    "mammogram",
    "pelvic ultrasound",
    "spinal MRI",
    "dental X-ray",
]

booking_templates = [
    "Could I arrange a {}?",
    "I would like to schedule a {}.",
    "Please help me reserve a slot for a {}.",
    "I need to make an appointment for a {}.",
    "Can you fit me in for a {}?",
    "I would like an appointment for a {} next week.",
    "Is there a free appointment for a {}?",
]

for template in booking_templates:
    for exam in exams:
        add(template.format(exam), ["book_appointment"])

appointment_refs = [
    "my appointment",
    "my examination",
    "my imaging appointment",
    "my existing booking",
    "tomorrow's scan",
    "my scheduled MRI",
    "my appointment next Monday",
    "the appointment I booked yesterday",
]

cancel_templates = [
    "Please cancel {}.",
    "I need to cancel {}.",
    "I would like to call off {}.",
    "Could you remove {} from the schedule?",
    "I will not be attending. Please cancel {}.",
    "I want to withdraw {}.",
]

reschedule_templates = [
    "Could you reschedule {}?",
    "I need to postpone {}.",
    "Please move {} to another day.",
    "I would like to change the date of {}.",
    "Can we rearrange {} for next week?",
    "I need a different time for {}.",
]

for ref in appointment_refs:
    for template in cancel_templates:
        add(
            template.format(ref),
            ["cancel_appointment"]
        )

    for template in reschedule_templates:
        add(
            template.format(ref),
            ["reschedule_appointment"]
        )

information = [
    "When does the clinic open?",
    "What time do you close?",
    "Could you tell me your business hours?",
    "Are you open on public holidays?",
    "Where is the imaging department located?",
    "How do I get to your clinic?",
    "Which documents are required?",
    "What should I bring to the examination?",
    "Do I need a referral?",
    "How long does an examination usually take?",
    "When will the results be available?",
    "How can I collect my results?",
    "What are the rules for cancelling appointments?",
    "Is there a cancellation fee?",
    "What is the procedure for changing a booking?",
    "How does appointment scheduling work?",
    "Can you explain the preparation instructions?",
    "Is parking available near the center?",
    "What examinations does your center offer?",
    "What is the difference between MRI and CT?",
    "Can you provide the clinic address?",
    "Could you explain your opening schedule?",
    "How much does the examination cost?",
    "Do you accept insurance?",
    "What are your weekend working hours?",
]

for text in information:
    add(text, ["ask_information"])

human = [
    "Please connect me to reception.",
    "Could I speak with a receptionist?",
    "I would prefer to talk to a real person.",
    "Put me through to the secretary please.",
    "Can a staff member help me?",
    "I need assistance from a human operator.",
    "Let me talk to someone at the clinic.",
    "Please transfer this call to your staff.",
    "I would rather speak with a person.",
    "Could you connect me with an employee?",
    "I need to speak to your medical secretary.",
    "May I talk to a member of your team?",
    "I want a human operator instead.",
    "Can you put a real person on the line?",
    "Please let me speak with reception.",
]

for text in human:
    add(text, ["human_transfer"])

emergencies = [
    "I am struggling to breathe.",
    "I have sudden severe chest pain.",
    "I am losing consciousness.",
    "I have uncontrolled heavy bleeding.",
    "Someone here has collapsed and is unconscious.",
    "I suddenly cannot move one side of my body.",
    "I have severe difficulty breathing.",
    "I am having a seizure.",
    "My relative is unconscious and not responding.",
    "I have sudden weakness and trouble speaking.",
    "I am bleeding heavily and feel faint.",
    "My breathing has become extremely difficult.",
]

for text in emergencies:
    add(text, ["emergency"])

negative_examples = [
    "Hello.",
    "Good morning.",
    "Good afternoon.",
    "Many thanks for your help.",
    "Goodbye.",
    "I understand.",
    "Okay.",
    "Yes.",
    "No.",
    "Maybe.",
    "I am not sure.",
    "Please repeat that.",
    "Could you say that again?",
    "I cannot hear you clearly.",
    "Let me think.",
    "I have already received the confirmation.",
    "I will call again later.",
    "I am just checking.",
    "That is all for now.",
    "I changed my mind.",
    "Please wait a moment.",
    "I have no further questions.",
    "I do not need anything else.",
    "Everything is fine.",
]

for text in negative_examples:
    add(text, [])

for ref in appointment_refs:
    add(
        f"I do not wish to cancel {ref}.",
        []
    )

    add(
        f"Please do not change {ref}.",
        []
    )

    add(
        f"I don't need to reschedule {ref}.",
        []
    )

    add(
        f"Do not cancel {ref}; move it to Friday instead.",
        ["reschedule_appointment"]
    )

    add(
        f"I want to keep {ref}, but tell me your opening hours.",
        ["ask_information"]
    )

    add(
        f"I am not cancelling {ref}. What documents should I bring?",
        ["ask_information"]
    )

info_clauses = [
    "tell me when the clinic opens",
    "explain which documents I need",
    "give me the clinic address",
    "tell me about the preparation instructions",
    "explain your weekend opening hours",
    "tell me when the results will be ready",
    "explain whether a referral is required",
    "provide information about the examination",
]

for exam in exams:
    for clause in random.sample(info_clauses, 4):
        add(
            f"Please arrange a {exam} and {clause}.",
            ["book_appointment", "ask_information"]
        )

for ref in appointment_refs:
    for clause in random.sample(info_clauses, 3):

        add(
            f"Please cancel {ref} and {clause}.",
            ["cancel_appointment", "ask_information"]
        )

        add(
            f"Please move {ref} to another day and {clause}.",
            ["reschedule_appointment", "ask_information"]
        )

new_booking_clauses = [
    "arrange another examination",
    "schedule a replacement appointment",
    "reserve a different examination",
    "make a fresh booking",
    "find me another appointment",
]

for ref in appointment_refs:
    for clause in new_booking_clauses:
        add(
            f"Cancel {ref} and {clause}.",
            ["cancel_appointment", "book_appointment"]
        )

for exam in exams:
    add(
        f"Arrange a {exam} and connect me to reception.",
        ["book_appointment", "human_transfer"]
    )

    add(
        f"Schedule a {exam}, explain the preparation, "
        "and connect me to a staff member.",
        [
            "book_appointment",
            "ask_information",
            "human_transfer"
        ]
    )

for ref in appointment_refs:
    add(
        f"Cancel {ref} and transfer me to reception.",
        ["cancel_appointment", "human_transfer"]
    )

    add(
        f"Move {ref} to next week and let me speak to a secretary.",
        ["reschedule_appointment", "human_transfer"]
    )

    add(
        f"Cancel {ref}, arrange a replacement booking, "
        "and tell me your working hours.",
        [
            "cancel_appointment",
            "book_appointment",
            "ask_information"
        ]
    )

for text in emergencies:
    symptom = text.rstrip(".")

    add(
        f"{symptom} and I need to speak to someone.",
        ["emergency", "human_transfer"]
    )

    add(
        f"{symptom} and I want an imaging appointment.",
        ["emergency", "book_appointment"]
    )

df = pd.DataFrame(
    rows,
    columns=["text"] + LABELS
)

df = df.sample(
    frac=1,
    random_state=42
).reset_index(drop=True)

assert not df["text"].map(normalize).duplicated().any()
assert not df.isna().any().any()
assert not (
    set(df["text"].map(normalize))
    & set(external["text"].map(normalize))
)

if OUTPUT.exists():
    raise FileExistsError(
        f"{OUTPUT} existe deja. Aucun ecrasement."
    )

df.to_csv(
    OUTPUT,
    index=False,
    encoding="utf-8-sig"
)

print("\n=== DATASET ENRICHI ===")
print("Dataset initial :", len(base))
print("Dataset enrichi :", len(df))
print("Nouvelles phrases :", len(df) - len(base))
print("Fichier :", OUTPUT)

print("\n=== DISTRIBUTION DES INTENTIONS ===")

for label in LABELS:
    print(f"{label:25s} : {df[label].sum()}")

counts = df[LABELS].sum(axis=1)

print("\n=== INTENTIONS PAR PHRASE ===")

for count, frequency in sorted(Counter(counts).items()):
    print(f"{count} intention(s) : {frequency}")

print("\nPhrases multi-intentions :", int((counts > 1).sum()))
print("Pourcentage multi-intentions :", round(
    100 * (counts > 1).mean(), 2
))

print("\n=== CONTROLES ===")
print("Doublons normalises : 0")
print("Valeurs manquantes : 0")
print("Chevauchement exact avec corpus externe : 0")
print("Dataset initial conserve.")
print("Donnees ajoutees : SYNTHETIQUES.")
print("AUCUN MODELE REENTRAINE.")
print("AUCUN ROUTEUR MODIFIE.")
print("AUCUNE RESERVATION EFFECTUEE.")
