import csv
import joblib
from pathlib import Path
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report

def load_data(path):
    with open(path, encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    return (
        [row["text"] for row in rows],
        [row["language"] for row in rows]
    )

train_x, train_y = load_data(
    "data/annotations/language_detection_augmented.csv"
)
test_x, test_y = load_data(
    "data/annotations/language_detection_test.csv"
)

baseline = joblib.load(
    "models/language_detection_baseline.joblib"
)

augmented_model = Pipeline([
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

augmented_model.fit(train_x, train_y)

pred_base = baseline.predict(test_x)
pred_aug = augmented_model.predict(test_x)

print("=== COMPARAISON DES MODELES ===")
print(
    "Baseline 90 phrases :",
    round(accuracy_score(test_y, pred_base) * 100, 2),
    "%"
)
print(
    "Modele augmente 148 phrases :",
    round(accuracy_score(test_y, pred_aug) * 100, 2),
    "%"
)

print("\n=== RAPPORT MODELE AUGMENTE ===")
print(classification_report(
    test_y,
    pred_aug,
    labels=["fr", "en", "arabizi"],
    zero_division=0
))

print("=== DIFFERENCES DE PREDICTION ===")

for text, expected, old, new in zip(
    test_x, test_y, pred_base, pred_aug
):
    if old != new:
        print("\nPhrase :", text)
        print("Attendu :", expected)
        print("Ancien :", old)
        print("Nouveau :", new)

output = Path("models/language_detection_augmented.joblib")
joblib.dump(augmented_model, output)

print("\nModele enregistre :", output)
