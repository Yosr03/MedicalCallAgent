
# STEP110_SHARED_MODELS
from functools import lru_cache

@lru_cache(maxsize=4)
def _shared_pretrained(factory, model_name, **kwargs):
    return factory.from_pretrained(model_name, **kwargs)

import torch
import joblib

from torch import nn
from transformers import AutoTokenizer, AutoModel
from sklearn.preprocessing import normalize
from time import perf_counter



# STEP112_SHARED_FRUSTRATION_RESOURCES
from pathlib import Path as _ResourcePath
from functools import lru_cache as _resource_cache
from threading import RLock as _ResourceLock

_frustration_resource_lock = _ResourceLock()


def _resource_key(path):
    resolved = _ResourcePath(path).resolve()
    stat = resolved.stat()
    return (
        str(resolved),
        stat.st_mtime_ns,
        stat.st_size
    )


@_resource_cache(maxsize=2)
def _load_frustration_checkpoint(key):
    return torch.load(
        key[0],
        map_location="cpu",
        weights_only=True
    )


@_resource_cache(maxsize=2)
def _load_frustration_features(key):
    return joblib.load(key[0])


def _shared_frustration_checkpoint(key):
    with _frustration_resource_lock:
        return _load_frustration_checkpoint(key)


def _shared_frustration_features(key):
    with _frustration_resource_lock:
        return _load_frustration_features(key)


class NeuralFrustrationDetector:

    def __init__(
        self,
        model_path="models/frustration_mlp_v3.pt",
        features_path="models/frustration_hybrid_features.joblib",
    ):
        self.checkpoint = _shared_frustration_checkpoint(_resource_key(model_path))

        self.features = _shared_frustration_features(_resource_key(features_path))

        self.threshold = float(
            self.checkpoint["threshold"]
        )

        self.tokenizer = _shared_pretrained(AutoTokenizer,
            self.checkpoint["encoder_name"],
            local_files_only=True,
        )

        self.encoder = _shared_pretrained(AutoModel,
            self.checkpoint["encoder_name"],
            local_files_only=True,
        ).eval()

        self.model = nn.Sequential(
            nn.Linear(448, 32),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(32, 1),
        )

        self.model.load_state_dict(
            self.checkpoint["model_state_dict"]
        )

        self.model.eval()

    @torch.inference_mode()
    def predict(self, text):

        if not isinstance(text, str) or not text.strip():
            return {
                "status": "invalid_input",
                "score": None,
                "label": None,
            }

        start = perf_counter()

        tokens = self.tokenizer(
            text,
            truncation=True,
            max_length=self.checkpoint["max_length"],
            return_tensors="pt",
        )

        hidden = self.encoder(**tokens).last_hidden_state
        mask = tokens["attention_mask"].unsqueeze(-1)

        pooled = (
            (hidden * mask).sum(dim=1)
            / mask.sum(dim=1).clamp(min=1)
        )

        semantic = (
            pooled - self.checkpoint["mean"]
        ) / self.checkpoint["std"]

        semantic = nn.functional.normalize(
            semantic, p=2, dim=1
        )

        sparse = self.features["tfidf"].transform([text])

        chars = torch.tensor(
            normalize(
                self.features["svd"].transform(sparse)
            ),
            dtype=torch.float32,
        )

        vector = torch.cat(
            [semantic, chars], dim=1
        ) * 10.0

        score = torch.sigmoid(
            self.model(vector)
        ).item()

        return {
            "status": "success",
            "label": int(score >= self.threshold),
            "score": score,
            "threshold": self.threshold,
            "method": "minilm_tfidf_mlp_v3",
            "latency_ms": (
                perf_counter() - start
            ) * 1000,
        }
