
# STEP110_SHARED_MODELS
from functools import lru_cache

@lru_cache(maxsize=4)
def _shared_pretrained(factory, model_name, **kwargs):
    return factory.from_pretrained(model_name, **kwargs)

import time

import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM


class MedicalTranslator:
    """Traduction des demandes vers l'anglais."""

    MODEL_NAME = "Helsinki-NLP/opus-mt-fr-en"

    def __init__(self):
        self.tokenizer = None
        self.model = None

    def _load_french_model(self):
        if self.model is None:
            self.tokenizer = _shared_pretrained(AutoTokenizer,
                self.MODEL_NAME
            )
            self.model = _shared_pretrained(AutoModelForSeq2SeqLM,
                self.MODEL_NAME
            )
            self.model.eval()

    def translate_to_english(self, text, language):
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Le texte ne doit pas etre vide.")

        if language == "en":
            return {
                "original": text,
                "translated": text,
                "source_language": "en",
                "status": "unchanged",
                "latency_ms": 0.0
            }

        if language == "arabizi":
            return {
                "original": text,
                "translated": None,
                "source_language": "arabizi",
                "status": "unsupported",
                "latency_ms": 0.0
            }

        if language != "fr":
            raise ValueError(
                f"Langue non prise en charge : {language}"
            )

        self._load_french_model()

        inputs = self.tokenizer(
            text,
            return_tensors="pt",
            truncation=True,
            max_length=128
        )

        start = time.perf_counter()

        with torch.inference_mode():
            output = self.model.generate(
                **inputs,
                max_new_tokens=100,
                num_beams=1
            )

        translation = self.tokenizer.decode(
            output[0],
            skip_special_tokens=True
        )

        elapsed_ms = (
            time.perf_counter() - start
        ) * 1000

        return {
            "original": text,
            "translated": translation,
            "source_language": "fr",
            "status": "translated",
            "latency_ms": round(elapsed_ms, 2)
        }


if __name__ == "__main__":
    translator = MedicalTranslator()

    examples = [
        ("Je voudrais réserver une IRM du genou.", "fr"),
        ("I want to cancel my appointment.", "en"),
        ("Nheb nbaddel el rendez-vous mte3i.", "arabizi")
    ]

    print("\n=== TEST DU MODULE DE TRADUCTION ===")

    for sentence, language in examples:
        result = translator.translate_to_english(
            sentence,
            language
        )
        print("\n", result)
