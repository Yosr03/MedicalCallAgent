
# STEP110_SHARED_MODELS
from functools import lru_cache

@lru_cache(maxsize=4)
def _shared_pretrained(factory, model_name, **kwargs):
    return factory.from_pretrained(model_name, **kwargs)

from pathlib import Path

import joblib
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModel


class LanguageDetector:
    """Detection fr/en/arabizi avec XLM-RoBERTa et classificateur adapte."""

    def __init__(
        self,
        model_path="models/xlmr_language_classifier.joblib"
    ):
        config = joblib.load(model_path)

        self.classifier = config["classifier"]
        self.max_length = config["max_length"]

        self.tokenizer = _shared_pretrained(AutoTokenizer,
            config["model_name"]
        )

        self.encoder = _shared_pretrained(AutoModel,
            config["model_name"]
        )
        self.encoder.eval()

    def predict(self, text):
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Le texte ne doit pas etre vide.")

        inputs = self.tokenizer(
            [text],
            padding=True,
            truncation=True,
            max_length=self.max_length,
            return_tensors="pt"
        )

        with torch.inference_mode():
            outputs = self.encoder(**inputs)

            mask = inputs["attention_mask"].unsqueeze(-1)

            embedding = (
                (outputs.last_hidden_state * mask).sum(dim=1)
                / mask.sum(dim=1).clamp(min=1)
            )

        probabilities = self.classifier.predict_proba(
            embedding.cpu().numpy()
        )[0]

        scores = {
            language: float(probability)
            for language, probability in zip(
                self.classifier.classes_,
                probabilities
            )
        }

        language = max(scores, key=scores.get)

        return {
            "language": language,
            "confidence": scores[language],
            "scores": scores
        }


if __name__ == "__main__":
    detector = LanguageDetector()

    examples = [
        "Je voudrais prendre un rendez-vous pour une IRM.",
        "I would like to book an MRI appointment.",
        "Nheb nekhou rendez-vous lel scanner.",
        "Mazelt ma jetnich confirmation.",
        "Can I book an IRM demain?"
    ]

    print("\n=== TEST DETECTEUR MULTILINGUE ===")

    for sentence in examples:
        result = detector.predict(sentence)

        print("\nPhrase :", sentence)
        print("Langue :", result["language"])
        print("Confiance :", f'{result["confidence"]:.2%}')
        print("Scores :", {
            key: round(value, 3)
            for key, value in result["scores"].items()
        })
