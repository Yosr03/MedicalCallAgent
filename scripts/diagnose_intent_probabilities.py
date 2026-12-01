import joblib
import numpy as np
import pandas as pd

from sklearn.metrics import (
    f1_score,
    accuracy_score,
    precision_score,
    recall_score,
)

saved = joblib.load(
    "models/multi_intent_augmented.joblib"
)

model = saved["model"]
labels = saved["labels"]

cases = [
    (
        "I want to make an appointment for an MRI and know your schedule.",
        ["book_appointment", "ask_information"]
    ),
    (
        "I don't want to cancel my appointment, I want to postpone it.",
        ["reschedule_appointment"]
    ),
    (
        "I want to cancel my old date and make a new appointment.",
        ["cancel_appointment", "book_appointment"]
    ),
    (
        "I want to cancel my old appointment and book a new one.",
        ["cancel_appointment", "book_appointment"]
    ),
    (
        "I want to book an MRI and know your opening hours.",
        ["book_appointment", "ask_information"]
    ),
    (
        "What is your cancellation policy?",
        ["ask_information"]
    ),
    (
        "I do not want to cancel my appointment.",
        []
    ),
    (
        "I want to speak to a human.",
        ["human_transfer"]
    ),
    (
        "I cannot breathe.",
        ["emergency"]
    ),
    (
        "Thank you very much.",
        []
    ),
]

print("\n=== ANALYSE DES PROBABILITES ===")

for text, expected in cases:

    probabilities = model.predict_proba([text])[0]

    print("\n" + "=" * 65)
    print("Phrase :", text)
    print("Attendu :", expected)

    for label, probability in sorted(
        zip(labels, probabilities),
        key=lambda item: item[1],
        reverse=True
    ):
        print(
            f"{label:25s} : {probability:.4f}"
            + ("  [ATTENDU]" if label in expected else "")
        )

    for threshold in [0.30, 0.35, 0.40, 0.45, 0.50]:

        predicted = [
            label
            for label, probability in zip(
                labels, probabilities
            )
            if probability >= threshold
        ]

        print(
            f"Seuil {threshold:.2f} : {predicted}"
        )


print("\n=== SENSIBILITE AU SEUIL ===")

df = pd.read_csv(
    "data/annotations/multi_intent_external_test.csv"
)

y_true = df[labels].to_numpy()

probabilities = model.predict_proba(
    df["text"].tolist()
)

print(
    f"{'Seuil':<8}"
    f"{'Exact':<10}"
    f"{'F1 micro':<12}"
    f"{'F1 macro':<12}"
    f"{'Precision':<12}"
    f"{'Rappel':<10}"
)

for threshold in [
    0.25, 0.30, 0.35, 0.40,
    0.45, 0.50, 0.55, 0.60
]:

    y_pred = (
        probabilities >= threshold
    ).astype(int)

    exact = accuracy_score(y_true, y_pred)

    f1_micro = f1_score(
        y_true, y_pred,
        average="micro",
        zero_division=0
    )

    f1_macro = f1_score(
        y_true, y_pred,
        average="macro",
        zero_division=0
    )

    precision = precision_score(
        y_true, y_pred,
        average="micro",
        zero_division=0
    )

    recall = recall_score(
        y_true, y_pred,
        average="micro",
        zero_division=0
    )

    print(
        f"{threshold:<8.2f}"
        f"{exact:<10.3f}"
        f"{f1_micro:<12.3f}"
        f"{f1_macro:<12.3f}"
        f"{precision:<12.3f}"
        f"{recall:<10.3f}"
    )

print("\n=== ANALYSE PAR INTENTION AU SEUIL 0.50 ===")

y_pred = (probabilities >= 0.50).astype(int)

for index, label in enumerate(labels):

    true_positive = np.sum(
        (y_true[:, index] == 1)
        & (y_pred[:, index] == 1)
    )

    false_positive = np.sum(
        (y_true[:, index] == 0)
        & (y_pred[:, index] == 1)
    )

    false_negative = np.sum(
        (y_true[:, index] == 1)
        & (y_pred[:, index] == 0)
    )

    print(
        f"{label:25s}"
        f" VP={true_positive}"
        f" FP={false_positive}"
        f" FN={false_negative}"
    )

print("\nDIAGNOSTIC TERMINE.")
print("AUCUN SEUIL MODIFIE.")
print("AUCUN MODELE REENTRAINE.")
print("AUCUN DATASET MODIFIE.")
print("AUCUNE RESERVATION EFFECTUEE.")
