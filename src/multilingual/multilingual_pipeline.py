import time

from src.multilingual.language_detector import LanguageDetector
from src.multilingual.translator import MedicalTranslator
from src.multilingual.arabizi_medical_normalizer import (
    ArabiziMedicalNormalizer
)
from src.multilingual.translation_guard import (
    check_translation,
    normalize_translated_terminology,
    restore_temporal_translation,
)
from src.ivr.safe_multi_intent_classifier import (
    SafeMultiIntentClassifier
)
from src.safety.multilingual_emergency import (
    detect_multilingual_emergency
)
from src.orchestration.confirmation_interruptions import (
    detect_confirmation_interruption
)


class MultilingualPipeline:

    def __init__(
        self,
        language_threshold=0.70,
        classifier=None
    ):

        self.language_detector = LanguageDetector()
        self.translator = MedicalTranslator()
        self.arabizi_normalizer = ArabiziMedicalNormalizer()
        self.classifier = (
            classifier
            if classifier is not None
            else SafeMultiIntentClassifier()
        )

        self.language_threshold = language_threshold

    def process(self, text):

        start = time.perf_counter()

        result = {
            "original": text,
            "language": None,
            "language_confidence": None,
            "normalized_text": None,
            "intents": [],
            "status": "needs_clarification",
            "reason": None,
            "requires_confirmation": False,
            "automatic_action_allowed": False,
            "booking_authorized": False,
            "timings_ms": {},
        }

        def finish(**updates):

            result.update(updates)

            result["timings_ms"]["total"] = round(
                (time.perf_counter() - start) * 1000,
                3
            )

            return result

        if not isinstance(text, str) or not text.strip():

            return finish(reason="empty_request")

        # 1. Emergency before language detection.

        if detect_multilingual_emergency(
            text
        )["emergency_detected"]:

            return finish(
                status="emergency_handoff",
                intents=["emergency"],
                reason="original_emergency"
            )

        # 2. Explicit human request.

        interruption = detect_confirmation_interruption(text)

        if interruption["action"] == "human_handoff":

            return finish(
                status="human_handoff_requested",
                intents=["human_transfer"],
                reason="explicit_human_request"
            )

        # Check controlled Arabizi handoff independently
        # of language confidence.

        arabizi_start = time.perf_counter()
        arabizi_candidate = self.arabizi_normalizer.normalize(text)

        result["timings_ms"]["arabizi_precheck"] = round(
            (time.perf_counter() - arabizi_start) * 1000,
            3
        )

        if arabizi_candidate["status"] in {
            "emergency_handoff",
            "human_handoff_requested"
        }:

            status = arabizi_candidate["status"]

            return finish(
                status=status,
                intents=[
                    "emergency"
                    if status == "emergency_handoff"
                    else "human_transfer"
                ],
                reason=arabizi_candidate["reason"]
            )

        # 3. Language identification.

        step = time.perf_counter()

        detected = self.language_detector.predict(text)

        result["timings_ms"]["language_detection"] = round(
            (time.perf_counter() - step) * 1000,
            3
        )

        language = detected["language"]
        confidence = float(detected["confidence"])

        result["language"] = language
        result["language_confidence"] = confidence

        if confidence < self.language_threshold:

            return finish(
                reason="uncertain_language"
            )

        # 4. Translation or normalization.

        step = time.perf_counter()

        if language == "en":

            english = text

        elif language == "fr":

            translation = self.translator.translate_to_english(
                text,
                language
            )

            english = translation.get("translated")

            if not english:

                return finish(
                    reason="translation_unavailable"
                )

            result["raw_translation"] = english

            english, corrections = (
                normalize_translated_terminology(
                    text,
                    english
                )
            )

            result["terminology_corrections"] = corrections


        elif language == "arabizi":

            result["arabizi_normalization"] = arabizi_candidate

            if arabizi_candidate["status"] != "normalized":

                return finish(
                    reason=arabizi_candidate["reason"]
                )

            english = arabizi_candidate["translated"]

        else:

            return finish(
                reason="unsupported_language"
            )

        result["timings_ms"]["normalization"] = round(
            (time.perf_counter() - step) * 1000,
            3
        )

        result["normalized_text"] = english

        # 5. Emergency after translation.
        # Safety has priority over translation consistency.

        if detect_multilingual_emergency(
            english
        )["emergency_detected"]:

            return finish(
                status="emergency_handoff",
                intents=["emergency"],
                reason="translated_emergency"
            )

        # 6. Medical translation consistency.

        if language == "fr":

            step = time.perf_counter()

            temporal = restore_temporal_translation(
                text, english
            )

            result["temporal_translation"] = temporal

            if temporal["status"] == "needs_clarification":
                return finish(
                    reason="temporal_translation_inconsistency"
                )

            english = temporal["translated"]
            result["normalized_text"] = english

            consistency = check_translation(
                text,
                english,
                "fr",
                "en"
            )

            result["translation_consistency"] = consistency

            result["timings_ms"]["translation_guard"] = round(
                (time.perf_counter() - step) * 1000,
                3
            )

            if not consistency["consistent"]:

                return finish(
                    reason="translation_inconsistency"
                )

        # 7. Classification.

        step = time.perf_counter()

        prediction = self.classifier.predict(english)

        result["timings_ms"]["classification"] = round(
            (time.perf_counter() - step) * 1000,
            3
        )

        result["raw_intents"] = prediction.get(
            "raw_intents", []
        )

        intents = prediction.get("intents", [])

        if (
            prediction["status"] == "emergency_handoff"
            or "emergency" in intents
        ):

            return finish(
                status="emergency_handoff",
                intents=["emergency"],
                reason="classified_emergency"
            )

        if "human_transfer" in intents:

            return finish(
                status="human_handoff_requested",
                intents=["human_transfer"],
                reason="classified_human_request"
            )

        return finish(
            intents=intents,
            status=prediction["status"],
            requires_confirmation=prediction.get(
                "requires_confirmation", False
            ),
            reason="classification_completed"
        )

