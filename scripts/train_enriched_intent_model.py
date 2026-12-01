import re
import time
import hashlib
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.model_selection import GroupShuffleSplit
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.multiclass import OneVsRestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    hamming_loss,
    classification_report,
)

LABELS = [
    "book_appointment",
    "cancel_appointment",
    "reschedule_appointment",
    "ask_information",
    "human_transfer",
    "emergency",
]

DATASET = Path(
    "data/annotations/multi_intent_enriched.csv"
)

OLD_MODEL = Path(
    "models/multi_intent_augmented.joblib"
)

NEW_MODEL = Path(
    "models/multi_intent_enriched.joblib"
)

ROUTER = Path(
    "src/orchestration/exam_conversation_router_v3.py"
)

def file_hash(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

protected = {
    path: file_hash(path)
    for path in [DATASET, OLD_MODEL, ROUTER]
}

if NEW_MODEL.exists():
    raise FileExistsError(
        f"{NEW_MODEL} existe deja. Aucun ecrasement."
    )

df = pd.read_csv(DATASET)

external = pd.read_csv(
    "data/annotations/multi_intent_external_test.csv"
)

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

    return re.sub(r"\W+", " ", text).strip()


groups = df["text"].map(family)

X = df["text"].to_numpy()
y = df[LABELS].to_numpy()

splitter = GroupShuffleSplit(
    n_splits=100,
    test_size=0.20,
    random_state=42
)

# Selection selon la couverture des labels,
# sans utiliser les performances du modele.

selected = None
best_distance = float("inf")

for train_idx, val_idx in splitter.split(
    X, y, groups
):

    y_train = y[train_idx]
    y_val = y[val_idx]

    if (y_train.sum(axis=0) < 2).any():
        continue

    if (y_val.sum(axis=0) < 2).any():
        continue

    if (y_train.sum(axis=0) == len(train_idx)).any():
        continue

    if (y_val.sum(axis=0) == len(val_idx)).any():
        continue

    distance = (
        abs(len(val_idx) / len(df) - 0.20)
        + np.abs(
            y_val.mean(axis=0) - y.mean(axis=0)
        ).mean()
    )

    if distance < best_distance:
        selected = (train_idx, val_idx)
        best_distance = distance

assert selected is not None, (
    "Aucune separation valide trouvee."
)

train_idx, val_idx = selected

X_train = X[train_idx]
X_val = X[val_idx]

y_train = y[train_idx]
y_val = y[val_idx]

train_groups = set(groups.iloc[train_idx])
val_groups = set(groups.iloc[val_idx])

assert not train_groups.intersection(val_groups)

print("\n=== SEPARATION PAR FAMILLES ===")

print("Dataset total :", len(df))
print("Entrainement :", len(X_train))
print("Validation :", len(X_val))
print("Familles entrainement :", len(train_groups))
print("Familles validation :", len(val_groups))
print("Familles communes : 0")

print("\n=== DISTRIBUTION TRAIN / VALIDATION ===")

for index, label in enumerate(LABELS):

    print(
        f"{label:25s}"
        f" train={y_train[:, index].sum():3d}"
        f" validation={y_val[:, index].sum():3d}"
    )


def create_model():

    return Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                analyzer="char",
                ngram_range=(2, 5)
            )
        ),
        (
            "classifier",
            OneVsRestClassifier(
                LogisticRegression(
                    class_weight="balanced",
                    max_iter=2000,
                    random_state=42
                )
            )
        )
    ])


def metrics(y_true, y_pred):

    return {
        "exact": accuracy_score(y_true, y_pred),

        "f1_micro": f1_score(
            y_true, y_pred,
            average="micro",
            zero_division=0
        ),

        "f1_macro": f1_score(
            y_true, y_pred,
            average="macro",
            zero_division=0
        ),

        "precision": precision_score(
            y_true, y_pred,
            average="micro",
            zero_division=0
        ),

        "recall": recall_score(
            y_true, y_pred,
            average="micro",
            zero_division=0
        ),

        "hamming": hamming_loss(
            y_true, y_pred
        ),
    }


def print_metrics(name, y_true, y_pred):

    print("\n---", name, "---")

    result = metrics(y_true, y_pred)

    for key, value in result.items():
        print(f"{key:15s} : {value:.4f}")

    return result


print("\n=== ENTRAINEMENT EXPERIMENTAL ===")

model = create_model()

start = time.perf_counter()

model.fit(X_train, y_train)

print(
    "Temps entrainement :",
    round(time.perf_counter() - start, 3),
    "s"
)

val_probabilities = model.predict_proba(X_val)

val_predictions = (
    val_probabilities >= 0.50
).astype(int)

print_metrics(
    "VALIDATION PAR FAMILLES - SEUIL 0.50",
    y_val,
    val_predictions
)

print("\n=== RAPPORT PAR INTENTION ===")

print(
    classification_report(
        y_val,
        val_predictions,
        target_names=LABELS,
        zero_division=0
    )
)

print("\n=== SENSIBILITE AU SEUIL ===")

print(
    f"{'Seuil':<8}"
    f"{'Exact':<10}"
    f"{'F1 micro':<12}"
    f"{'F1 macro':<12}"
    f"{'Precision':<12}"
    f"{'Rappel':<10}"
)

for threshold in [
    0.30, 0.35, 0.40, 0.45,
    0.50, 0.55, 0.60, 0.65
]:

    predicted = (
        val_probabilities >= threshold
    ).astype(int)

    result = metrics(y_val, predicted)

    print(
        f"{threshold:<8.2f}"
        f"{result['exact']:<10.3f}"
        f"{result['f1_micro']:<12.3f}"
        f"{result['f1_macro']:<12.3f}"
        f"{result['precision']:<12.3f}"
        f"{result['recall']:<10.3f}"
    )


print("\n=== ENTRAINEMENT DU CANDIDAT COMPLET ===")

candidate = create_model()

start = time.perf_counter()

candidate.fit(X, y)

print("Phrases utilisees :", len(X))

print(
    "Temps entrainement complet :",
    round(time.perf_counter() - start, 3),
    "s"
)


print("\n=== BENCHMARK CORPUS DE DEVELOPPEMENT ===")

old_saved = joblib.load(OLD_MODEL)

assert old_saved["labels"] == LABELS

old_model = old_saved["model"]

X_dev = external["text"].tolist()
y_dev = external[LABELS].to_numpy()

old_predictions = (
    old_model.predict_proba(X_dev) >= 0.50
).astype(int)

new_predictions = (
    candidate.predict_proba(X_dev) >= 0.50
).astype(int)

old_metrics = print_metrics(
    "ANCIEN MODELE - 66 PHRASES",
    y_dev,
    old_predictions
)

new_metrics = print_metrics(
    "NOUVEAU MODELE - 551 PHRASES",
    y_dev,
    new_predictions
)

print("\n=== COMPARAISON ===")

for key in old_metrics:

    before = old_metrics[key]
    after = new_metrics[key]

    print(
        f"{key:15s} : "
        f"{before:.4f} -> {after:.4f}"
        f" | delta={after-before:+.4f}"
    )


print("\n=== ERREURS DU NOUVEAU MODELE ===")

for index, text in enumerate(X_dev):

    if np.array_equal(
        y_dev[index],
        new_predictions[index]
    ):
        continue

    expected = [
        label for label, value in zip(
            LABELS, y_dev[index]
        )
        if value == 1
    ]

    actual = [
        label for label, value in zip(
            LABELS, new_predictions[index]
        )
        if value == 1
    ]

    print("\nPhrase :", text)
    print("Attendu :", expected)
    print("Prediction :", actual)


print("\n=== LATENCE CLASSIFICATION SEULE ===")

for name, current_model in [
    ("Ancien", old_model),
    ("Nouveau", candidate)
]:

    current_model.predict_proba([X_dev[0]])

    times = []

    for _ in range(3):
        for text in X_dev:

            start = time.perf_counter()

            current_model.predict_proba([text])

            times.append(
                1000 * (
                    time.perf_counter() - start
                )
            )

    print(
        name,
        "| moyenne :", round(np.mean(times), 3), "ms",
        "| P95 :", round(np.percentile(times, 95), 3), "ms"
    )


for path, expected_hash in protected.items():

    assert file_hash(path) == expected_hash, (
        f"Fichier protege modifie : {path}"
    )


joblib.dump(
    {
        "model": candidate,
        "labels": LABELS,
        "threshold": 0.50,
        "training_samples": len(df),
        "training_families": len(set(groups)),
        "dataset_sha256": protected[DATASET],
        "status": "experimental_candidate",
    },
    NEW_MODEL
)

print("\n=== SAUVEGARDE ===")
print("Modele candidat :", NEW_MODEL)
print("Seuil provisoire : 0.50")
print("Ancien modele conserve : OK")
print("Integrite du dataset : OK")
print("Integrite du routeur V3 : OK")
print("MODELE CANDIDAT NON ACTIVE.")
print("AUCUNE RESERVATION EFFECTUEE.")
print("AUCUN TEST VOCAL EFFECTUE.")
