from pathlib import Path
from collections import Counter

import pandas as pd
import joblib

labels = [
    "book_appointment",
    "cancel_appointment",
    "reschedule_appointment",
    "ask_information",
    "human_transfer",
    "emergency",
]

datasets = {}

for path in sorted(
    Path("data/annotations").glob("multi_intent*.csv")
):
    df = pd.read_csv(path)
    datasets[path.stem] = df

    print("\n" + "=" * 60)
    print("DATASET :", path.name)
    print("Nombre de phrases :", len(df))
    print("Doublons textuels :", df["text"].duplicated().sum())
    print("Valeurs manquantes :", df.isna().sum().sum())

    print("\nDistribution des intentions :")

    for label in labels:
        print(f"  {label} : {df[label].sum()}")

    counts = df[labels].sum(axis=1)

    print("\nNombre d'intentions par phrase :")

    for count, frequency in sorted(Counter(counts).items()):
        print(f"  {count} intention(s) : {frequency}")

    print("\nCombinaisons multi-intentions :")

    combinations = Counter()

    for _, row in df.iterrows():
        active = tuple(
            label for label in labels
            if row[label] == 1
        )

        if len(active) > 1:
            combinations[active] += 1

    for combination, frequency in combinations.items():
        print("  ", combination, ":", frequency)

    print("\nPhrases multi-intentions :")

    for _, row in df[counts > 1].iterrows():
        print(" -", row["text"])


print("\n=== VERIFICATION TRAIN / TEST ===")

def normalize(text):
    return " ".join(str(text).casefold().split())

train = datasets.get("multi_intent_augmented")
test = datasets.get("multi_intent_external_test")

if train is not None and test is not None:
    train_texts = set(train["text"].map(normalize))
    test_texts = set(test["text"].map(normalize))

    overlap = train_texts & test_texts

    print("Phrases communes train/test :", len(overlap))

    for text in sorted(overlap):
        print("DOUBLON :", text)


print("\n=== DATASET ARABIZI ===")

arabizi = pd.read_csv(
    "data/annotations/arabizi_english_pairs_pilot.csv"
)

print("Nombre de paires :", len(arabizi))
print("Doublons :", arabizi["arabizi"].duplicated().sum())
print(arabizi.to_string(index=False))


print("\n=== STRUCTURE DES MODELES ===")

for path in sorted(Path("models").glob("multi_intent*.joblib")):
    model = joblib.load(path)

    print("\nModele :", path.name)
    print("Type :", type(model).__name__)

    if isinstance(model, dict):
        for key, value in model.items():
            print("Cle :", key)
            print("Type :", type(value).__name__)

            if isinstance(value, (str, int, float, list, tuple)):
                print("Valeur :", value)

            elif hasattr(value, "get_params"):
                print("Parametres :", value.get_params(deep=False))


print("\nAUDIT TERMINE.")
print("AUCUN MODELE REENTRAINE.")
print("AUCUNE RESERVATION EFFECTUEE.")
