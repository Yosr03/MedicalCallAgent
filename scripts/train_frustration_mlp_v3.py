import csv
import json
import random
import copy
import joblib
from collections import Counter
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from transformers import AutoTokenizer, AutoModel
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, confusion_matrix
)

from src.frustration.lexical_detector import detect_frustration

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)
torch.set_num_threads(4)

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

with open(
    "data/annotations/frustration_600.csv",
    encoding="utf-8"
) as f:
    rows = list(csv.DictReader(f))

families = {}

for row in rows:
    family = row["family_id"]
    label = int(row["label"])

    if family in families:
        assert families[family] == label

    families[family] = label

# Merge related categories to reduce semantic leakage.
related_categories = {
    "repetition": "repetition",
    "repeated_question": "repetition",
    "lost_context": "repetition",
    "misunderstanding": "misunderstanding",
    "wrong_answer": "misunderstanding",
    "bad_recognition": "misunderstanding",
    "system_failure": "system_failure",
    "failed_dialogue": "system_failure",
    "booking_failure": "system_failure",
    "repeated_failure": "system_failure",
    "implicit_frustration": "implicit_frustration",
    "implicit_complaint": "implicit_frustration",
    "no_progress": "implicit_frustration",
    "loss_of_patience": "loss_of_patience",
    "robot_annoyance": "loss_of_patience",
    "dialogue_exhaustion": "loss_of_patience",
    "external_dissatisfaction": "external_dissatisfaction",
    "schedule_constraint": "external_dissatisfaction",
    "external_negative": "external_dissatisfaction",
    "medical_emotion": "medical_emotion",
    "pain": "medical_emotion",
    "exam_anxiety": "medical_emotion",
}

# Preserve the original family for weighting.
for row in rows:
    row["original_family_id"] = row["family_id"]

# Merge selected overlapping categories for splitting.
for row in rows:
    category = row["category"]

    if category in related_categories:
        row["family_id"] = (
            "cluster_" + related_categories[category]
        )

families = {}

for row in rows:
    family = row["family_id"]
    label = int(row["label"])

    if family in families:
        assert families[family] == label

    families[family] = label

groups = sorted(families)

train_groups, remaining = train_test_split(
    groups,
    test_size=0.4,
    random_state=SEED,
    stratify=[families[g] for g in groups],
)

val_groups, test_groups = train_test_split(
    remaining,
    test_size=0.5,
    random_state=SEED,
    stratify=[families[g] for g in remaining],
)

partitions = {
    "train": set(train_groups),
    "validation": set(val_groups),
    "test": set(test_groups),
}

assert not partitions["train"] & partitions["test"]
assert not partitions["train"] & partitions["validation"]
assert not partitions["validation"] & partitions["test"]

indices = {
    name: [
        i for i, row in enumerate(rows)
        if row["family_id"] in group_set
    ]
    for name, group_set in partitions.items()
}

print("\n=== GROUPED DATA SPLIT ===")

for name, ids in indices.items():
    print(name, len(ids), "samples")

print("FAMILY LEAKAGE: NONE")

print("\n=== LOADING MULTILINGUAL MINILM ===")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
encoder = AutoModel.from_pretrained(MODEL_NAME)

encoder.eval()

for parameter in encoder.parameters():
    parameter.requires_grad = False

print("\n=== EXTRACTING EMBEDDINGS ===")

start = perf_counter()
vectors = []

with torch.inference_mode():
    for offset in range(0, len(rows), 8):
        batch = rows[offset:offset+8]

        tokens = tokenizer(
            [r["text"] for r in batch],
            padding=True,
            truncation=True,
            max_length=128,
            return_tensors="pt",
        )

        hidden = encoder(**tokens).last_hidden_state

        mask = tokens["attention_mask"].unsqueeze(-1)

        pooled = (
            (hidden * mask).sum(dim=1)
            / mask.sum(dim=1).clamp(min=1)
        )

        vectors.append(pooled.cpu())

        print(
            "Embedded:",
            min(offset+8, len(rows)),
            "/", len(rows),
            flush=True,
        )

X = torch.cat(vectors).clone()

y = torch.tensor(
    [int(row["label"]) for row in rows],
    dtype=torch.float32,
)

print("EMBEDDING SHAPE:", tuple(X.shape))
print("EXTRACTION SECONDS:", round(perf_counter()-start, 3))

# Normalization fitted exclusively on training data.
mean = X[indices["train"]].mean(dim=0)
std = X[indices["train"]].std(dim=0).clamp(min=1e-6)

X = (X - mean) / std

print("\n=== CHARACTER TF-IDF FEATURES ===")

tfidf = TfidfVectorizer(
    analyzer="char",
    ngram_range=(2, 5),
    min_df=2,
    max_features=6000,
    sublinear_tf=True,
    strip_accents="unicode",
)

train_texts = [
    rows[i]["text"] for i in indices["train"]
]

tfidf.fit(train_texts)

sparse_features = tfidf.transform(
    [row["text"] for row in rows]
)

svd = TruncatedSVD(
    n_components=64,
    random_state=SEED,
)

svd.fit(sparse_features[indices["train"]])

char_features = torch.tensor(
    normalize(svd.transform(sparse_features)),
    dtype=torch.float32,
)

semantic_features = torch.nn.functional.normalize(
    X, p=2, dim=1
)

X = torch.cat(
    [semantic_features, char_features],
    dim=1,
) * 10.0

print("HYBRID FEATURE SHAPE:", tuple(X.shape))

family_sizes = Counter(
    rows[i]["original_family_id"]
    for i in indices["train"]
)

weights = torch.tensor([
    1.0 / family_sizes.get(
        row["original_family_id"], 1
    )
    for row in rows
], dtype=torch.float32)

weights = weights / weights[indices["train"]].mean()


train_ids = indices["train"]
val_ids = indices["validation"]
test_ids = indices["test"]

model = nn.Sequential(
    nn.Linear(X.shape[1], 32),
    nn.ReLU(),
    nn.Dropout(0.3),
    nn.Linear(32, 1),
)

optimizer = torch.optim.AdamW(
    model.parameters(),
    lr=0.0005,
    weight_decay=0.01,
)

criterion = nn.BCEWithLogitsLoss()

loader = DataLoader(
    TensorDataset(X[train_ids], y[train_ids], weights[train_ids]),
    batch_size=16,
    shuffle=True,
    generator=torch.Generator().manual_seed(SEED),
)

best_loss = float("inf")
best_state = None
best_epoch = 0
patience = 20
stale = 0
history = []

print("\n=== MLP TRAINING ===")

for epoch in range(1, 101):
    model.train()
    losses = []

    for features, labels, batch_weights in loader:
        optimizer.zero_grad()

        logits = model(features).squeeze(-1)
        individual_losses = nn.functional.binary_cross_entropy_with_logits(
            logits, labels, reduction="none"
        )
        loss = (individual_losses * batch_weights).mean()

        loss.backward()
        optimizer.step()

        losses.append(loss.item())

    model.eval()

    with torch.no_grad():
        val_logits = model(X[val_ids]).squeeze(-1)
        val_loss = criterion(
            val_logits, y[val_ids]
        ).item()

    train_loss = float(np.mean(losses))

    history.append({
        "epoch": epoch,
        "train_loss": train_loss,
        "validation_loss": val_loss,
    })

    print(
        f"Epoch {epoch:03d} | "
        f"train={train_loss:.4f} | "
        f"val={val_loss:.4f}"
    )

    if val_loss < best_loss - 1e-5:
        best_loss = val_loss
        best_state = copy.deepcopy(model.state_dict())
        best_epoch = epoch
        stale = 0
    else:
        stale += 1

    if stale >= patience:
        print("EARLY STOPPING")
        break

model.load_state_dict(best_state)
model.eval()

with torch.no_grad():
    val_scores = torch.sigmoid(
        model(X[val_ids]).squeeze(-1)
    ).numpy()

# Threshold selection on validation only.
candidates = []

for threshold in np.arange(0.30, 0.81, 0.05):
    pred = (val_scores >= threshold).astype(int)

    score = f1_score(
        y[val_ids].numpy(), pred, zero_division=0
    )

    negative = y[val_ids].numpy() == 0
    fpr = float(pred[negative].mean())
    candidates.append((float(score), float(threshold), fpr))

eligible = [c for c in candidates if c[2] <= 0.20]
if eligible:
    best_f1, threshold, validation_fpr = max(
        eligible, key=lambda c: (c[0], -c[2], c[1])
    )
else:
    best_f1, threshold, validation_fpr = min(
        candidates, key=lambda c: (c[2], -c[0])
    )
    print("WARNING: NO THRESHOLD MEETS FPR TARGET")
print("VALIDATION FALSE POSITIVE RATE:", validation_fpr)

print("\nBEST EPOCH:", best_epoch)
print("VALIDATION F1:", round(best_f1, 4))
print("SELECTED THRESHOLD:", round(threshold, 2))

with torch.no_grad():
    scores = torch.sigmoid(
        model(X[test_ids]).squeeze(-1)
    ).numpy()

actual = y[test_ids].numpy().astype(int)
predicted = (scores >= threshold).astype(int)

lexical = [
    detect_frustration(rows[i]["text"])["label"]
    for i in test_ids
]

def metrics(actual, predicted):
    tn, fp, fn, tp = confusion_matrix(
        actual, predicted, labels=[0, 1]
    ).ravel()

    return {
        "accuracy": float(accuracy_score(actual, predicted)),
        "precision": float(precision_score(
            actual, predicted, zero_division=0
        )),
        "recall": float(recall_score(
            actual, predicted, zero_division=0
        )),
        "f1": float(f1_score(
            actual, predicted, zero_division=0
        )),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
        "false_positive_rate": float(fp / (fp + tn)),
    }

results = {
    "evaluation": "synthetic_grouped_internal_test",
    "test_samples": len(test_ids),
    "threshold": threshold,
    "best_epoch": best_epoch,
    "lexical": metrics(actual, lexical),
    "neural": metrics(actual, predicted),
}

print("\n=== SAME TEST SET COMPARISON ===")
print(json.dumps(results, indent=2))

print("\n=== NEURAL RESULTS BY LANGUAGE ===")

for language in ["fr", "en", "arabizi"]:
    positions = [
        j for j, i in enumerate(test_ids)
        if rows[i]["language"] == language
    ]

    print(language, metrics(
        actual[positions],
        predicted[positions]
    ))

print("\n=== NEURAL ERRORS ===")

for j, i in enumerate(test_ids):
    if actual[j] != predicted[j]:
        print(
            rows[i]["language"],
            rows[i]["text"],
            "expected:", actual[j],
            "predicted:", predicted[j],
            "score:", round(float(scores[j]), 4),
        )

report = Path("evaluation/frustration")
report.mkdir(parents=True, exist_ok=True)

(report / "mlp_v3_metrics.json").write_text(
    json.dumps(results, indent=2),
    encoding="utf-8",
)

(report / "training_history_v3.json").write_text(
    json.dumps(history, indent=2),
    encoding="utf-8",
)

(report / "grouped_split_v3.json").write_text(
    json.dumps(
        {k: sorted(v) for k, v in partitions.items()},
        indent=2,
    ),
    encoding="utf-8",
)

Path("models").mkdir(exist_ok=True)

torch.save({
    "model_state_dict": model.state_dict(),
    "encoder_name": MODEL_NAME,
    "input_dim": X.shape[1],
    "hidden_dims": [32],
    "mean": mean,
    "std": std,
    "threshold": threshold,
    "max_length": 128,
    "seed": SEED,
    "best_epoch": best_epoch,
}, "models/frustration_mlp_v3.pt")

joblib.dump(
    {"tfidf": tfidf, "svd": svd},
    "models/frustration_hybrid_features.joblib",
)

print("\nMODEL SAVED: models/frustration_mlp_v2.pt")
print("WP5 NEURAL TRAINING: SUCCESS")
print("NO ROUTER MODIFIED")
print("NO DATABASE MODIFIED")
