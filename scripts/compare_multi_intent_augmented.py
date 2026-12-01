import csv
from pathlib import Path

import joblib
import numpy as np

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score
)

TRAIN_PATH = Path("data/annotations/multi_intent_augmented.csv")
TEST_PATH = Path("data/annotations/multi_intent_external_test.csv")

OLD_MODEL_PATH = Path("models/multi_intent_baseline.joblib")
NEW_MODEL_PATH = Path("models/multi_intent_augmented.joblib")

LABELS = [
    "book_appointment",
    "cancel_appointment",
    "reschedule_appointment",
    "ask_information",
    "human_transfer",
    "emergency",
]


def load_dataset(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    X = [row["text"] for row in rows]

    Y = np.array([
        [int(row[label]) for label in LABELS]
        for row in rows
    ])

    return X, Y


X_train, Y_train = load_dataset(TRAIN_PATH)
X_test, Y_test = load_dataset(TEST_PATH)

old_saved = joblib.load(OLD_MODEL_PATH)
old_model = old_saved["model"]

assert old_saved["labels"] == LABELS, "Classes incompatibles."

new_model = Pipeline([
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

print("=== ENTRAINEMENT DU MODELE ENRICHI ===")
print("Phrases d'entrainement :", len(X_train))
print("Phrases de developpement :", len(X_test))

new_model.fit(X_train, Y_train)

old_predictions = old_model.predict(X_test)
new_predictions = new_model.predict(X_test)


def evaluate(name, predictions):
    precision = precision_score(
        Y_test, predictions,
        average="micro",
        zero_division=0
    )

    recall = recall_score(
        Y_test, predictions,
        average="micro",
        zero_division=0
    )

    f1_micro = f1_score(
        Y_test, predictions,
        average="micro",
        zero_division=0
    )

    f1_macro = f1_score(
        Y_test, predictions,
        average="macro",
        zero_division=0
    )

    print(f"\n=== {name} ===")
    print("Precision micro :", round(precision, 4))
    print("Rappel micro :", round(recall, 4))
    print("F1 micro :", round(f1_micro, 4))
    print("F1 macro :", round(f1_macro, 4))

    return f1_micro


old_f1 = evaluate("MODELE INITIAL", old_predictions)
new_f1 = evaluate("MODELE ENRICHI", new_predictions)

print("\n=== COMPARAISON PAR INTENTION ===")

old_scores = f1_score(
    Y_test,
    old_predictions,
    average=None,
    zero_division=0
)

new_scores = f1_score(
    Y_test,
    new_predictions,
    average=None,
    zero_division=0
)

for label, old_score, new_score in zip(
    LABELS, old_scores, new_scores
):
    print(
        label,
        "| ancien :", round(float(old_score), 4),
        "| nouveau :", round(float(new_score), 4)
    )

print("\nEvolution F1 micro :",
      round((new_f1 - old_f1) * 100, 2),
      "points")

NEW_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

joblib.dump(
    {
        "model": new_model,
        "labels": LABELS,
        "threshold": 0.5
    },
    NEW_MODEL_PATH
)

print("\nNouveau modele enregistre :", NEW_MODEL_PATH)

print("\n=== TESTS DE SECURITE ===")

safety_examples = [
    "I do not want to cancel my appointment.",
    "Please do not cancel my appointment.",
    "I cannot breathe and need an MRI.",
    "I am bleeding heavily."
]

for sentence in safety_examples:
    prediction = new_model.predict([sentence])[0]

    intents = [
        label
        for label, value in zip(LABELS, prediction)
        if value == 1
    ]

    print("\nPhrase :", sentence)
    print("Intentions ML :", intents)

print("\nComparaison terminee.")
