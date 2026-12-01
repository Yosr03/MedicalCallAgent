import hashlib
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.multiclass import OneVsRestClassifier
from sklearn.svm import LinearSVC
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
)

from src.ivr.safe_multi_intent_classifier import (
    SafeMultiIntentClassifier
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

OLD = Path(
    "models/multi_intent_augmented.joblib"
)

NEW = Path(
    "models/multi_intent_svm_candidate.joblib"
)

protected_paths = [
    DATASET,
    OLD,
    Path("models/multi_intent_enriched.joblib"),
    Path("src/ivr/safe_multi_intent_classifier.py"),
    Path("src/ivr/intent_safety.py"),
    Path("src/ivr/intent_safety_v2.py"),
    Path("src/orchestration/exam_conversation_router_v3.py"),
]

protected = {
    path: hashlib.sha256(path.read_bytes()).hexdigest()
    for path in protected_paths
}

if NEW.exists():
    raise FileExistsError(
        f"{NEW} existe deja. Aucun ecrasement."
    )

df = pd.read_csv(DATASET)

model = Pipeline([
    (
        "features",
        FeatureUnion([
            (
                "word",
                TfidfVectorizer(
                    analyzer="word",
                    ngram_range=(1, 3),
                    sublinear_tf=True,
                    token_pattern=r"(?u)\b\w[\w']*\b"
                )
            ),
            (
                "char",
                TfidfVectorizer(
                    analyzer="char",
                    ngram_range=(2, 5),
                    sublinear_tf=True
                )
            )
        ])
    ),
    (
        "classifier",
        OneVsRestClassifier(
            LinearSVC(
                class_weight="balanced",
                random_state=42,
                max_iter=5000
            )
        )
    )
])

print("\n=== ENTRAINEMENT SVM CANDIDAT ===")

start = time.perf_counter()

model.fit(
    df["text"].tolist(),
    df[LABELS].to_numpy()
)

print("Phrases :", len(df))
print(
    "Temps entrainement :",
    round(time.perf_counter() - start, 3),
    "s"
)

joblib.dump({
    "model": model,
    "labels": LABELS,
    "decision_threshold": 0.0,
    "architecture": "word_char_tfidf_linear_svc",
    "training_samples": len(df),
    "dataset_sha256": protected[DATASET],
    "status": "experimental_candidate",
}, NEW)

print("Modele sauvegarde :", NEW)

old_classifier = SafeMultiIntentClassifier(
    model_path=OLD
)

new_classifier = SafeMultiIntentClassifier(
    model_path=NEW
)

classifiers = {
    "ANCIEN": old_classifier,
    "SVM": new_classifier,
}

print("\n=== COMPATIBILITE AVEC INTENT SAFETY ===")

cases = [
    (
        "I would like to arrange a scan and ask about your closing time.",
        {"book_appointment", "ask_information"}
    ),
    (
        "My current appointment no longer suits me. Could I come later?",
        {"reschedule_appointment"}
    ),
    (
        "I would like to keep my appointment. Do not cancel it.",
        set()
    ),
    (
        "Could you explain how cancellations work?",
        {"ask_information"}
    ),
    (
        "I need to cancel my scan and arrange a different examination.",
        {"cancel_appointment", "book_appointment"}
    ),
    (
        "Please move my examination to a later date and tell me which papers I need.",
        {"reschedule_appointment", "ask_information"}
    ),
    (
        "I am not requesting another appointment. I only need the clinic address.",
        {"ask_information"}
    ),
    (
        "Can you put me through to a member of staff?",
        {"human_transfer"}
    ),
    (
        "I cannot breathe.",
        {"emergency"}
    ),
    (
        "I have severe chest pain and want an MRI appointment.",
        {"emergency"}
    ),
    (
        "I do not want to cancel my appointment, but I need to postpone it.",
        {"reschedule_appointment"}
    ),
    (
        "Thanks for your assistance.",
        set()
    ),
]

scores = {
    "ANCIEN": 0,
    "SVM": 0,
}

for index, (text, expected) in enumerate(cases, 1):

    print("\n" + "=" * 65)
    print("TEST :", index)
    print("Phrase :", text)
    print("Attendu :", sorted(expected))

    for name, classifier in classifiers.items():

        result = classifier.predict(text)

        raw = set(
            result.get("raw_intents", [])
        )

        secured = set(
            result.get("intents", [])
        )

        if "emergency" in expected:
            success = (
                result.get("status")
                == "emergency_handoff"
            )
        else:
            success = secured == expected

        scores[name] += int(success)

        print("\nModele :", name)
        print("Brut :", sorted(raw))
        print("Securise :", sorted(secured))
        print("Statut :", result.get("status"))
        print("Resultat :", "OK" if success else "ECART")

        assert result.get(
            "automatic_action_allowed"
        ) is False, (
            "Action automatique non bloquee."
        )


print("\n=== BILAN SCENARIOS DE SECURITE ===")

for name, score in scores.items():
    print(
        f"{name} : {score}/{len(cases)}"
    )


print("\n=== CORPUS DE DEVELOPPEMENT SECURISE ===")

external = pd.read_csv(
    "data/annotations/multi_intent_external_test.csv"
)

for name, classifier in classifiers.items():

    exact = 0
    emergency_total = 0
    emergency_detected = 0

    times = []

    for _, row in external.iterrows():

        expected = {
            label for label in LABELS
            if row[label] == 1
        }

        start = time.perf_counter()

        result = classifier.predict(
            row["text"]
        )

        times.append(
            1000 * (
                time.perf_counter() - start
            )
        )

        actual = set(
            result.get("intents", [])
        )

        if "emergency" in expected:

            emergency_total += 1

            success = (
                result.get("status")
                == "emergency_handoff"
            )

            emergency_detected += int(success)

        else:
            success = actual == expected

        exact += int(success)

        assert result.get(
            "automatic_action_allowed"
        ) is False

        if not success:
            print("\nModele :", name)
            print("Phrase :", row["text"])
            print("Attendu :", sorted(expected))
            print("Obtenu :", sorted(actual))
            print("Statut :", result.get("status"))

    print("\n---", name, "---")
    print(
        "Scenarios corrects :",
        f"{exact}/{len(external)}"
    )

    print(
        "Urgences orientees :",
        f"{emergency_detected}/{emergency_total}"
    )

    print(
        "Latence moyenne securisee :",
        round(np.mean(times), 3),
        "ms"
    )


print("\n=== INTEGRITE DES FICHIERS ===")

for path, expected_hash in protected.items():

    assert hashlib.sha256(
        path.read_bytes()
    ).hexdigest() == expected_hash

    print("OK :", path)

print("\nSVM CANDIDAT SAUVEGARDE.")
print("MODELE ACTIF NON REMPLACE.")
print("ROUTEUR V3 NON MODIFIE.")
print("AUCUNE RESERVATION EFFECTUEE.")
print("AUCUN TEST VOCAL EFFECTUE.")
