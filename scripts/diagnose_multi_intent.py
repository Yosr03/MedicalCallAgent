import csv
import numpy as np

from sklearn.model_selection import KFold
from sklearn.metrics import f1_score
from scripts.train_multi_intent_baseline import build_model, LABELS

with open(
    "data/annotations/multi_intent_pilot.csv",
    encoding="utf-8-sig",
    newline=""
) as f:
    rows = list(csv.DictReader(f))

X = [row["text"] for row in rows]

Y = np.array([
    [int(row[label]) for label in LABELS]
    for row in rows
])

kf = KFold(n_splits=3, shuffle=True, random_state=42)

probabilities = np.zeros(Y.shape, dtype=float)

for train_idx, test_idx in kf.split(X):
    model = build_model()

    model.fit(
        [X[i] for i in train_idx],
        Y[train_idx]
    )

    probabilities[test_idx] = model.predict_proba(
        [X[i] for i in test_idx]
    )

print("\n=== COMPARAISON DES SEUILS ===")

for threshold in [0.3, 0.4, 0.5, 0.6]:
    predicted = (probabilities >= threshold).astype(int)

    print(
        "Seuil :", threshold,
        "| F1 micro :",
        round(f1_score(Y, predicted, average="micro", zero_division=0), 4),
        "| F1 macro :",
        round(f1_score(Y, predicted, average="macro", zero_division=0), 4)
    )

print("\n=== ERREURS AU SEUIL 0.5 ===")

predicted = (probabilities >= 0.5).astype(int)

for i, sentence in enumerate(X):
    if not np.array_equal(Y[i], predicted[i]):
        expected = [
            label for label, value in zip(LABELS, Y[i])
            if value == 1
        ]

        obtained = [
            label for label, value in zip(LABELS, predicted[i])
            if value == 1
        ]

        print("\nPhrase :", sentence)
        print("Attendu :", expected)
        print("Predit :", obtained)

print("\nDiagnostic termine.")
