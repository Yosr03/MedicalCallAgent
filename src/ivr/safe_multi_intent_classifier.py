from pathlib import Path

import joblib

from src.ivr.intent_safety_v2 import secure_intents_v2

from src.ivr.administrative_coherence import (
    apply_administrative_coherence
)


DEFAULT_MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "models"
    / "multi_intent_augmented.joblib"
)


class SafeMultiIntentClassifier:

    def __init__(self, model_path=DEFAULT_MODEL_PATH):
        saved = joblib.load(model_path)

        self.model = saved["model"]
        self.labels = saved["labels"]

    def predict(self, text):
        if not isinstance(text, str) or not text.strip():
            return {
                "intents": [],
                "status": "needs_clarification",
                "automatic_action_allowed": False,
                "requires_confirmation": False,
            }

        prediction = self.model.predict([text])[0]

        raw_intents = [
            label
            for label, value in zip(self.labels, prediction)
            if value == 1
        ]

        secured = secure_intents_v2(text, raw_intents)

        return apply_administrative_coherence(
            text,
            {"text": text, "raw_intents": raw_intents, **secured}
        )
