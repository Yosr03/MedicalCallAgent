import csv
import joblib
import numpy as np

from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    hamming_loss
)

MODEL_PATH = "models/multi_intent_baseline.joblib"
TEST_PATH = "data/annotations/multi_intent_external_test.csv"

saved = joblib.load(MODEL_PATH)

model = saved["model"]
labels = saved["labels"]

with open(TEST_PATH, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

X = [row["text"] for row in rows]

Y = np.array([
    [int(row[label]) for label in labels]
    for row in rows
])

predictions = model.predict(X)

print("=== EVALUATION SUR LE JEU DE TEST ===")
print("Phrases :", len(X))

print("\n=== METRIQUES GLOBALES ===")

print(
    "Precision micro :",
    round(precision_score(Y, predictions, average="micro", zero_division=0), 4)
)

print(
    "Rappel micro :",
    round(recall_score(Y, predictions, average="micro", zero_division=0), 4)
)

print(
    "F1 micro :",
    round(f1_score(Y, predictions, average="micro", zero_division=0), 4)
)

print(
    "F1 macro :",
    round(f1_score(Y, predictions, average="macro", zero_division=0), 4)
)

print(
    "Hamming loss :",
    round(hamming_loss(Y, predictions), 4)
)

print("\n=== F1 PAR INTENTION ===")

scores = f1_score(
    Y,
    predictions,
    average=None,
    zero_division=0
)

for label, score in zip(labels, scores):
    print(label, ":", round(float(score), 4))

print("\n=== ANALYSE DES ERREURS ===")

errors = 0

for i, sentence in enumerate(X):
    if not np.array_equal(Y[i], predictions[i]):
        errors += 1

        expected = [
            label
            for label, value in zip(labels, Y[i])
            if value == 1
        ]

        obtained = [
            label
            for label, value in zip(labels, predictions[i])
            if value == 1
        ]

        print("\nPhrase :", sentence)
        print("Attendu :", expected)
        print("Predit :", obtained)

print("\nPhrases avec au moins une erreur :", errors)
print("Phrases totalement correctes :", len(X) - errors)
