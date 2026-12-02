from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

from src.orchestration.dialogue_manager import DialogueManager
from src.orchestration.safe_exam_pipeline import process_english_exam


class EnglishExamAdapter:

    MODEL_NAME = "Helsinki-NLP/opus-mt-en-fr"

    def __init__(self):
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.MODEL_NAME
        )
        self.model = AutoModelForSeq2SeqLM.from_pretrained(
            self.MODEL_NAME
        )
        self.model.eval()

    def translate(self, text):

        from src.multilingual.translation_guard import (
            controlled_exam_translation
        )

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
