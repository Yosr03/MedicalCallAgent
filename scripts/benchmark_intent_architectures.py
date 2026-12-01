import time
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
import joblib

from sklearn.model_selection import GroupKFold
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.multiclass import OneVsRestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
)

# Recuperation de la fonction family existante
# sans executer le script d'entrainement.

import ast
import re

source = Path(
    "scripts/train_enriched_intent_model.py"
)

tree = ast.parse(
    source.read_text(encoding="utf-8-sig")
)

selected_nodes = []

for node in tree.body:

    if isinstance(node, ast.Assign):

        names = [
            target.id
            for target in node.targets
            if isinstance(target, ast.Name)
        ]

        if any(
            name in ["exams", "references"]
            for name in names
        ):
            selected_nodes.append(node)

    elif isinstance(node, ast.FunctionDef):
        if node.name == "family":
            selected_nodes.append(node)

module = ast.Module(
    body=selected_nodes,
    type_ignores=[]
)

namespace = {"re": re}

exec(
    compile(module, "<family>", "exec"),
    namespace
)

family = namespace["family"]

LABELS = [
    "book_appointment",
    "cancel_appointment",
    "reschedule_appointment",
    "ask_information",
    "human_transfer",
    "emergency",
]

protected_paths = [
    Path("models/multi_intent_augmented.joblib"),
    Path("models/multi_intent_enriched.joblib"),
    Path("data/annotations/multi_intent_enriched.csv"),
    Path("src/orchestration/exam_conversation_router_v3.py"),
]

protected = {
    path: hashlib.sha256(path.read_bytes()).hexdigest()
    for path in protected_paths
}

df = pd.read_csv(
    "data/annotations/multi_intent_enriched.csv"
)

external = pd.read_csv(
    "data/annotations/multi_intent_external_test.csv"
)

X = df["text"].to_numpy()
y = df[LABELS].to_numpy()

groups = df["text"].map(family).to_numpy()

X_dev = external["text"].to_numpy()
y_dev = external[LABELS].to_numpy()


def char_features():
    return TfidfVectorizer(
        analyzer="char",
        ngram_range=(2, 5),
        sublinear_tf=True
    )


def word_features():
    return TfidfVectorizer(
        analyzer="word",
        ngram_range=(1, 3),
        sublinear_tf=True,
        token_pattern=r"(?u)\b\w[\w']*\b"
    )


def combined_features():
    return FeatureUnion([
        ("word", word_features()),
        ("char", char_features())
    ])


def logistic():
    return OneVsRestClassifier(
        LogisticRegression(
            class_weight="balanced",
            max_iter=2000,
            random_state=42
        )
    )


def create_model(name):

    if name == "A_char_LR":

        features = TfidfVectorizer(
            analyzer="char",
            ngram_range=(2, 5)
        )

        classifier = logistic()

    elif name == "B_word_LR":

        features = word_features()
        classifier = logistic()

    elif name == "C_combined_LR":

        features = combined_features()
        classifier = logistic()

    elif name == "D_combined_SVM":

        features = combined_features()

        classifier = OneVsRestClassifier(
            LinearSVC(
                class_weight="balanced",
                random_state=42,
                max_iter=5000
            )
        )

    else:
        raise ValueError(name)

    return Pipeline([
        ("features", features),
        ("classifier", classifier)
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
    }


names = [
    "A_char_LR",
    "B_word_LR",
    "C_combined_LR",
    "D_combined_SVM",
]

splitter = GroupKFold(n_splits=5)

splits = list(
    splitter.split(X, y, groups)
)

for train_idx, val_idx in splits:

    assert not (
        set(groups[train_idx])
        & set(groups[val_idx])
    )

    assert (y[train_idx].sum(axis=0) > 0).all()

    assert (
        y[train_idx].sum(axis=0)
        < len(train_idx)
    ).all()

print("\n=== BENCHMARK VALIDATION CROISEE ===")
print("Phrases :", len(X))
print("Familles :", len(set(groups)))
print("Folds :", len(splits))

results = []

for name in names:

    print("\n" + "=" * 65)
    print("MODELE :", name)

    oof = np.zeros_like(y)

    fold_scores = []

    start = time.perf_counter()

    for fold, (train_idx, val_idx) in enumerate(
        splits, 1
    ):

        model = create_model(name)

        model.fit(
            X[train_idx],
            y[train_idx]
        )

        prediction = model.predict(
            X[val_idx]
        )

        oof[val_idx] = prediction

        score = f1_score(
            y[val_idx],
            prediction,
            average="macro",
            zero_division=0
        )

        fold_scores.append(score)

        print(
            f"Fold {fold} | "
            f"train={len(train_idx)} | "
            f"val={len(val_idx)} | "
            f"F1 macro={score:.4f}"
        )

    result = metrics(y, oof)

    print("\nMETRIQUES HORS ENTRAINEMENT :")

    for key, value in result.items():
        print(f"{key:15s} : {value:.4f}")

    print(
        "Ecart-type F1 macro folds :",
        round(np.std(fold_scores), 4)
    )

    print("\nF1 PAR INTENTION :")

    scores = f1_score(
        y, oof,
        average=None,
        zero_division=0
    )

    for label, score in zip(LABELS, scores):
        print(f"{label:25s} : {score:.4f}")

    print(
        "Temps validation croisee :",
        round(time.perf_counter() - start, 3),
        "s"
    )

    # Entrainement complet uniquement en memoire
    # pour comparer le corpus de developpement.

    full_model = create_model(name)
    full_model.fit(X, y)

    dev_prediction = full_model.predict(X_dev)

    dev_result = metrics(
        y_dev,
        dev_prediction
    )

    print("\nCORPUS DE DEVELOPPEMENT :")

    for key, value in dev_result.items():
        print(f"{key:15s} : {value:.4f}")

    times = []

    for _ in range(3):
        for text in X_dev:

            start = time.perf_counter()

            full_model.predict([text])

            times.append(
                1000 * (
                    time.perf_counter() - start
                )
            )

    latency = np.mean(times)

    print(
        "Latence moyenne :",
        round(latency, 3),
        "ms"
    )

    results.append({
        "model": name,
        "cv_exact": result["exact"],
        "cv_f1_micro": result["f1_micro"],
        "cv_f1_macro": result["f1_macro"],
        "dev_exact": dev_result["exact"],
        "dev_f1_micro": dev_result["f1_micro"],
        "dev_f1_macro": dev_result["f1_macro"],
        "latency_ms": latency,
    })


print("\n=== ANCIEN MODELE DE REFERENCE ===")

old = joblib.load(
    "models/multi_intent_augmented.joblib"
)

old_prediction = old["model"].predict(X_dev)

for key, value in metrics(
    y_dev, old_prediction
).items():
    print(f"{key:15s} : {value:.4f}")


print("\n=== TABLEAU COMPARATIF FINAL ===")

report = pd.DataFrame(results)

print(
    report.round(4).to_string(index=False)
)

print("\n=== INTEGRITE DES FICHIERS ===")

for path, expected_hash in protected.items():

    assert (
        hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
        == expected_hash
    )

    print("OK :", path)

print("\nBENCHMARK TERMINE.")
print("AUCUN MODELE ACTIF MODIFIE.")
print("AUCUN NOUVEAU MODELE SAUVEGARDE.")
print("AUCUN DATASET MODIFIE.")
print("AUCUN ROUTEUR MODIFIE.")
print("AUCUNE RESERVATION EFFECTUEE.")
