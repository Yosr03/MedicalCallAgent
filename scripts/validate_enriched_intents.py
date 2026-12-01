import re
from pathlib import Path
from collections import Counter

import pandas as pd

LABELS = [
    "book_appointment",
    "cancel_appointment",
    "reschedule_appointment",
    "ask_information",
    "human_transfer",
    "emergency",
]

path = Path(
    "data/annotations/multi_intent_enriched.csv"
)

df = pd.read_csv(path)

base = pd.read_csv(
    "data/annotations/multi_intent_augmented.csv"
)

external = pd.read_csv(
    "data/annotations/multi_intent_external_test.csv"
)

def normalize(text):
    return re.sub(
        r"\W+", " ", text.casefold()
    ).strip()

def active_labels(row):
    return [
        label for label in LABELS
        if row[label] == 1
    ]

print("\n=== VALIDATION STRUCTURELLE ===")

assert list(df.columns) == ["text"] + LABELS
assert not df.isna().any().any()
assert df[LABELS].isin([0, 1]).all().all()
assert not df["text"].map(normalize).duplicated().any()

base_texts = set(base["text"].map(normalize))
enriched_texts = set(df["text"].map(normalize))
external_texts = set(external["text"].map(normalize))

assert base_texts.issubset(enriched_texts)
assert not enriched_texts.intersection(external_texts)

print("Structure : OK")
print("Labels binaires : OK")
print("Dataset initial conserve : OK")
print("Chevauchement exact externe : 0")

print("\n=== COMBINAISONS D'INTENTIONS ===")

combinations = Counter(
    tuple(active_labels(row))
    for _, row in df.iterrows()
)

for combination, count in combinations.most_common():
    print(
        count,
        ":",
        " + ".join(combination)
        if combination else "NO_INTENT"
    )

print("\n=== PHRASES AVEC NEGATION ===")

negation = df["text"].str.contains(
    r"\b(?:not|never|don't|cannot|no)\b",
    case=False,
    regex=True
)

for _, row in df[negation].iterrows():
    print(row["text"])
    print("  Labels :", active_labels(row))

print("\n=== QUESTIONS ADMINISTRATIVES ===")

questions = df["text"].str.contains(
    r"\b(?:policy|procedure|rules|fee)\b",
    case=False,
    regex=True
)

for _, row in df[questions].iterrows():
    print(row["text"])
    print("  Labels :", active_labels(row))

print("\n=== ANNULATION + RESERVATION ===")

combined = df[
    (df["cancel_appointment"] == 1)
    & (df["book_appointment"] == 1)
]

print("Nombre :", len(combined))

for _, row in combined.head(12).iterrows():
    print(row["text"])
    print("  Labels :", active_labels(row))

print("\n=== PHRASES AVEC TROIS INTENTIONS ===")

for _, row in df[df[LABELS].sum(axis=1) == 3].iterrows():
    print(row["text"])
    print("  Labels :", active_labels(row))

print("\n=== FAMILLES DE FORMULATIONS ===")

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

references = [
    "my appointment",
    "my examination",
    "my imaging appointment",
    "my existing booking",
    "tomorrow's scan",
    "my scheduled MRI",
    "my appointment next Monday",
    "the appointment I booked yesterday",
]

def family(text):
    text = text.casefold()

    for value in sorted(
        exams, key=len, reverse=True
    ):
        text = re.sub(
            re.escape(value.casefold()),
            " EXAM ",
            text
        )

    for value in sorted(
        references, key=len, reverse=True
    ):
        text = re.sub(
            re.escape(value.casefold()),
            " APPOINTMENT ",
            text
        )

    return normalize(text)

families = df["text"].map(family)

counts = Counter(families)

print("Nombre de phrases :", len(df))
print("Nombre de familles detectees :", len(counts))
print("Familles repetees :", sum(
    count > 1 for count in counts.values()
))

print("\nPrincipales familles :")

for name, count in counts.most_common(20):
    print(f"{count:3d} | {name}")

print("\n=== COHERENCE DES LABELS PAR FAMILLE ===")

audit = df.copy()
audit["family"] = families

conflicts = 0

for name, group in audit.groupby("family"):

    signatures = group[LABELS].drop_duplicates()

    if len(signatures) > 1:
        conflicts += 1

        print("\nCONFLIT POTENTIEL :", name)

        for _, row in group.iterrows():
            print(row["text"], active_labels(row))

print("\nFamilles avec labels divergents :", conflicts)

print("\n=== BILAN ===")
print("Validation structurelle : REUSSIE")
print("Validation semantique : A EXAMINER")
print("AUCUN DATASET MODIFIE.")
print("AUCUN MODELE REENTRAINE.")
print("AUCUN ROUTEUR MODIFIE.")
print("AUCUNE RESERVATION EFFECTUEE.")
