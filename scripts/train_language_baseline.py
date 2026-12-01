import csv
from pathlib import Path

import joblib
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import classification_report, confusion_matrix

dataset = Path("data/annotations/language_detection_pilot.csv")

with dataset.open(encoding="utf-8-sig", newline="") as file:
    rows = list(csv.DictReader(file))

texts = [row["text"] for row in rows]
labels = [row["language"] for row in rows]

model = Pipeline([
    ("tfidf", TfidfVectorizer(
        analyzer="char",
        ngram_range=(2, 5),
        lowercase=True,
        sublinear_tf=True
    )),
    ("classifier", LogisticRegression(
        max_iter=2000,
        class_weight="balanced"
    ))
])

cv = StratifiedKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

predictions = cross_val_predict(
    model,
    texts,
    labels,
    cv=cv
)

classes = ["fr", "en", "arabizi"]

print("=== VALIDATION CROISEE ===")
print(classification_report(
    labels,
    predictions,
    labels=classes,
    zero_division=0
))

print("=== MATRICE DE CONFUSION ===")
print("Ordre :", classes)
print(confusion_matrix(
    labels,
    predictions,
    labels=classes
))

print("\n=== ERREURS ===")
errors = 0

for text, expected, predicted in zip(texts, labels, predictions):
    if expected != predicted:
        errors += 1
        print(f"[{expected} -> {predicted}] {text}")

print("Nombre d'erreurs :", errors)

model.fit(texts, labels)

output = Path("models/language_detection_baseline.joblib")
output.parent.mkdir(parents=True, exist_ok=True)
joblib.dump(model, output)

print("\n=== MODELE ENREGISTRE ===")
print(output)

print("\n=== TEST EXPLORATOIRE ===")

examples = [
    "Je veux réserver un scanner.",
    "I need to change my appointment.",
    "Nheb nekhou rendez-vous lel scanner.",
    "3andi maw3ed w nheb nbaddlou.",
    "Can I book an IRM demain?"
]

for sentence in examples:
    predicted = model.predict([sentence])[0]
    probabilities = model.predict_proba([sentence])[0]
    confidence = max(probabilities)

    print(
        f"{predicted:8s} | "
        f"{confidence:.2%} | "
        f"{sentence}"
    )
