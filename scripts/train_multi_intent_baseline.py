import csv
from pathlib import Path

import joblib
import numpy as np

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import Pipeline
from sklearn.model_selection import KFold
from sklearn.metrics import f1_score, precision_score, recall_score


DATASET = Path("data/annotations/multi_intent_pilot.csv")
MODEL_PATH = Path("models/multi_intent_baseline.joblib")

LABELS = [
    "book_appointment",
    "cancel_appointment",
    "reschedule_appointment",
    "ask_information",
    "human_transfer",
    "emergency",
]

with DATASET.open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

X = [row["text"] for row in rows]

Y = np.array([
    [int(row[label]) for label in LABELS]
    for row in rows
])


def build_model():
    return Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                analyzer="char",
                ngram_range=(2, 5),
                lowercase=True
            )
        ),
        (
            "classifier",
            OneVsRestClassifier(
                LogisticRegression(
                    max_iter=2000,
                    class_weight="balanced"
                )
            )
        )
    ])


print("=== ENTRAINEMENT MULTI-INTENTIONS ===")
print("Phrases :", len(X))
print("Classes :", len(LABELS))

# Evaluation exploratoire par validation croisee.
kf = KFold(
    n_splits=3,
    shuffle=True,
    random_state=42
)

predictions = np.zeros_like(Y)

for fold, (train_idx, test_idx) in enumerate(kf.split(X), 1):
    model = build_model()

    X_train = [X[i] for i in train_idx]
    X_test = [X[i] for i in test_idx]

    model.fit(X_train, Y[train_idx])

    predictions[test_idx] = model.predict(X_test)

    print(f"Fold {fold} : {len(test_idx)} phrases evaluees")


print("\n=== RESULTATS EXPLORATOIRES ===")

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

print("\n=== F1 PAR INTENTION ===")

scores = f1_score(
    Y,
    predictions,
    average=None,
    zero_division=0
)

for label, score in zip(LABELS, scores):
    print(label, ":", round(float(score), 4))


# Entrainement final sur toutes les phrases du pilote.
final_model = build_model()
final_model.fit(X, Y)

MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

joblib.dump(
    {
        "model": final_model,
        "labels": LABELS,
        "threshold": 0.5
    },
    MODEL_PATH
)

print("\nModele enregistre :", MODEL_PATH)


print("\n=== PREDICTIONS DE DEMONSTRATION ===")

examples = [
    "I want to book an MRI appointment.",
    "Can I cancel my appointment and know your opening hours?",
    "I need to change my CT scan appointment.",
    "I do not want to cancel my appointment."
]

for sentence in examples:
    prediction = final_model.predict([sentence])[0]

    detected = [
        label
        for label, value in zip(LABELS, prediction)
        if value == 1
    ]

    print("\nPhrase :", sentence)
    print("Intentions :", detected)
