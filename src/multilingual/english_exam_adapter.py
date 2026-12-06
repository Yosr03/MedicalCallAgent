
# STEP110_SHARED_MODELS
from functools import lru_cache

@lru_cache(maxsize=4)
def _shared_pretrained(factory, model_name, **kwargs):
    return factory.from_pretrained(model_name, **kwargs)

from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

from src.orchestration.dialogue_manager import DialogueManager
from src.orchestration.safe_exam_pipeline import process_english_exam


class EnglishExamAdapter:

    MODEL_NAME = "Helsinki-NLP/opus-mt-en-fr"

    def __init__(self):
        self.tokenizer = _shared_pretrained(AutoTokenizer,
            self.MODEL_NAME
        )
        self.model = _shared_pretrained(AutoModelForSeq2SeqLM,
            self.MODEL_NAME
        )
        self.model.eval()

    def translate(self, text):

        from src.multilingual.translation_guard import (
            controlled_exam_translation
        )

        normalized = " ".join(
            text.casefold().strip().rstrip(".!").split()
        )

        exact_translations = {
            "chest ct scan": "Scanner thoracique",
            "a chest ct scan": "Scanner thoracique",
            "ct scan of the chest": "Scanner thoracique",
            "ct scan of my chest": "Scanner thoracique",
            "ct scan of the thorax": "Scanner thoracique",
            "mri of my right knee": "IRM du genou droit",
            "mri of the right knee": "IRM du genou droit",
            "right knee mri": "IRM du genou droit",
            "mri of my left knee": "IRM du genou gauche",
            "mri of the left knee": "IRM du genou gauche",
            "left knee mri": "IRM du genou gauche",
            "brain mri": "IRM cerebrale",
            "mri of the brain": "IRM cerebrale",

            "a chest x-ray": "Radiographie du thorax",
            "chest x-ray": "Radiographie du thorax",
            "a bilateral mammography": "Mammographie bilat\u00e9rale",
            "bilateral mammography": "Mammographie bilat\u00e9rale",
            "a bilateral mammogram": "Mammographie bilat\u00e9rale",
            "bilateral mammogram": "Mammographie bilat\u00e9rale"
        }

        # STEP112_5_7_CONTROLLED_REQUESTS
        import re

        request = re.fullmatch(
            r"(?:i would like to|i want to|i need to) "
            r"(?:book|schedule|have|get) "
            r"(?:a|an) "
            r"(chest ct scan|thoracic ct scan|"
            r"abdominal ultrasound|"
            r"ultrasound of the abdomen|"
            r"brain mri|"
            r"right knee mri|left knee mri)",
            normalized
        )

        if request:
            labels = {
                "chest ct scan": "un scanner thoracique",
                "thoracic ct scan": "un scanner thoracique",
                "abdominal ultrasound": "une echographie abdominale",
                "ultrasound of the abdomen": "une echographie abdominale",
                "brain mri": "une IRM cerebrale",
                "right knee mri": "une IRM du genou droit",
                "left knee mri": "une IRM du genou gauche"
            }

            return (
                "Je voudrais prendre rendez-vous pour "
                + labels[request.group(1)]
            )

        if normalized in exact_translations:
            return exact_translations[normalized]

        controlled = controlled_exam_translation(text)

        if controlled is not None:
            return controlled

        inputs = self.tokenizer(
            text,
            return_tensors="pt",
            truncation=True,
            max_length=128,
        )

        outputs = self.model.generate(
            **inputs,
            max_new_tokens=80,
            num_beams=4,
        )

        return self.tokenizer.decode(
            outputs[0],
            skip_special_tokens=True,
        )

    def process(self, text, dialogue=None):
        manager = dialogue if dialogue is not None else DialogueManager()

        # Controle des urgences avant la traduction.
        if manager.check_emergency(text):
            return {
                "original": text,
                "translated": None,
                "status": "emergency_handoff",
                "exam": None,
                "dialogue_stage": manager.state.stage,
                "booking_authorized": False,
            }

        if manager.state.stage == "human_transfer_required":
            return {
                "original": text,
                "translated": None,
                "status": "emergency_handoff",
                "exam": None,
                "dialogue_stage": manager.state.stage,
                "booking_authorized": False,
            }

        translated = self.translate(text)

        result = process_english_exam(
            original=text,
            translated=translated,
            dialogue=manager,
        )

        return {
            "original": text,
            "translated": translated,
            **result,
        }
