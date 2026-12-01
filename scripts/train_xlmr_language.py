import csv
import time
from pathlib import Path

import joblib
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModel
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix

MODEL_NAME = "papluca/xlm-roberta-base-language-detection"
BATCH_SIZE = 8

def read_dataset(path):
    with open(path, encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))

    return (
        [row["text"] for row in rows],
        [row["language"] for row in rows]
    )

print("=== CHARGEMENT DES DONNEES ===")

train_texts, train_labels = read_dataset(
    "data/annotations/language_detection_pilot.csv"
)

test_texts, test_labels = read_dataset(
    "data/annotations/language_detection_test.csv"
)

print("Entrainement :", len(train_texts))
print("Test :", len(test_texts))

print("\n=== CHARGEMENT XLM-ROBERTA ===")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
encoder = AutoModel.from_pretrained(MODEL_NAME)
encoder.eval()

def extract_embeddings(texts):
    vectors = []

    with torch.inference_mode():
        for start in range(0, len(texts), BATCH_SIZE):
            batch = texts[start:start + BATCH_SIZE]

            inputs = tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=64,
                return_tensors="pt"
            )

            outputs = encoder(**inputs)

            mask = inputs["attention_mask"].unsqueeze(-1)

            embeddings = (
                (outputs.last_hidden_state * mask).sum(dim=1)
                / mask.sum(dim=1).clamp(min=1)
            )

            vectors.append(embeddings.cpu().numpy())

    return np.vstack(vectors)

start = time.perf_counter()

print("\n=== EXTRACTION EMBEDDINGS TRAIN ===")
X_train = extract_embeddings(train_texts)
print("Dimensions :", X_train.shape)

print("\n=== EXTRACTION EMBEDDINGS TEST ===")
X_test = extract_embeddings(test_texts)
print("Dimensions :", X_test.shape)

print("\n=== ENTRAINEMENT CLASSIFICATEUR ===")

classifier = LogisticRegression(
    max_iter=3000,
    class_weight="balanced"
)

classifier.fit(X_train, train_labels)

predictions = classifier.predict(X_test)

print("\n=== RESULTATS XLM-ROBERTA ===")

print("Accuracy :", round(
    accuracy_score(test_labels, predictions) * 100, 2
), "%")

print(classification_report(
    test_labels,
    predictions,
    labels=["fr", "en", "arabizi"],
    zero_division=0
))

print("Matrice de confusion :")
print(confusion_matrix(
    test_labels,
    predictions,
    labels=["fr", "en", "arabizi"]
))

print("\n=== ERREURS ===")

for text, expected, predicted in zip(
    test_texts, test_labels, predictions
):
    if expected != predicted:
        print(f"[{expected} -> {predicted}] {text}")

output = Path("models/xlmr_language_classifier.joblib")
output.parent.mkdir(parents=True, exist_ok=True)

joblib.dump({
    "model_name": MODEL_NAME,
    "classifier": classifier,
    "max_length": 64
}, output)

print("\nModele enregistre :", output)
print("Duree totale :", round(
    time.perf_counter() - start, 2
), "secondes")
