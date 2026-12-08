
def is_exact_catalogue_exam(text):
    import csv
    import re
    import unicodedata
    from pathlib import Path

    if not isinstance(text, str) or "?" in text:
        return False

    def normalize(value):
        value = unicodedata.normalize("NFKD", value.casefold())
        value = "".join(
            c for c in value
            if not unicodedata.combining(c)
        )
        return " ".join(value.split()).strip(" .!")

    normalized = re.sub(
        r"^(?:un|une|le|la)\s+",
        "",
        normalize(text)
    )

    aliases = {
        "irm du cerveau": "irm cerebrale",
        "irm de cerveau": "irm cerebrale"
    }

    normalized = aliases.get(normalized, normalized)

    try:
        with Path("data/exams/catalogue_examens.csv").open(
            encoding="utf-8-sig"
        ) as f:
            matches = [
                row for row in csv.DictReader(f)
                if aliases.get(
                    normalize(row["exam_name"]),
                    normalize(row["exam_name"])
                ) == normalized
            ]
    except (OSError, ValueError):
        return False

    return len(matches) == 1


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



def explicit_english_request(text):

    import re

    text = " ".join(text.lower().strip().split())

    prefix = re.match(
        r"^(?:i need|i want|i would like|i have|"
        r"can i|could i|may i|please book)\s+",
        text
    )

    if not prefix:
        return False

    remaining = text[prefix.end():]

    if not re.fullmatch(r"[a-z\s.,?!'-]+", remaining):
        return False

    allowed = {
        "a", "an", "the", "to", "for", "of", "my",
        "book", "schedule", "get", "have", "need",
        "appointment", "examination", "exam",
        "mri", "ct", "scan", "x-ray", "ultrasound",
        "brain", "head", "knee", "chest", "back",
        "shoulder", "abdomen", "ankle", "wrist",
        "right", "left", "both",
        "today", "tomorrow", "morning", "afternoon",
        "evening", "next", "this", "week", "please"
    }

    words = re.findall(r"[a-z]+(?:-[a-z]+)?", remaining)

    return bool(words) and all(
        word in allowed for word in words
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

        result["language_detection_method"] = "xlmr"
        result["raw_detected_language"] = language
        result["raw_language_confidence"] = confidence

        english_override = (
            language == "arabizi"
            and arabizi_candidate["status"] != "normalized"
            and explicit_english_request(text)
        )

        if english_override:
            language = "en"
            result["language"] = "en"
            result["language_confidence"] = None
            result["language_detection_method"] = (
                "explicit_english_rule"
            )



        import re

        tunisian_script_override = (
            (
                bool(re.search(r"[\u0600-\u06ff]", text))
                or bool(re.search(
                    r"\b(?:nheb|n7eb|n7ib|nhib|wa9tech|"
                    r"chnowa|chneya|chniya|win|fama|"
                    r"te5dmou|tekhdmou|te7lou)\b",
                    text.casefold()
                ))
            )
            and arabizi_candidate.get("status") == "normalized"
        )

        if tunisian_script_override:
            language = "arabizi"
            result["language"] = "arabizi"
            result["language_confidence"] = None
            result["language_detection_method"] = (
                "controlled_tunisian_script"
            )

        catalogue_override = (
            getattr(self, "_ivr_booking_context", False)
            and is_exact_catalogue_exam(text)
            and not english_override
        )

        if catalogue_override:
            language = "fr"
            result["language"] = "fr"
            result["language_confidence"] = None
            result["language_detection_method"] = (
                "contextual_exact_catalogue"
            )


        if (
            not english_override
            and not catalogue_override
            and not tunisian_script_override
            and confidence < self.language_threshold
        ):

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

            # STEP111_GENERIC_CT
            import unicodedata

            generic_request = unicodedata.normalize(
                "NFKD", text.casefold()
            )

            generic_request = "".join(
                c for c in generic_request
                if not unicodedata.combining(c)
            )

            generic_request = " ".join(
                generic_request.strip().rstrip(".!").split()
            )

            if re.fullmatch(
                r"(?:bonjour\s*,?\s*)?"
                r"(?:je voudrais|je souhaite|je veux)"
                r"\s+(?:faire|passer)\s+un\s+scanner",
                generic_request
            ):
                english = "I would like to have a CT scan"
                result["controlled_generic_ct"] = True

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

        # STEP111_ENGLISH_THORACIC_NORMALIZATION
        # Only complete, affirmative examination requests.
        # Never remove dates, negation or protocol information.
        if (
            language == "en"
            and prediction.get("status") == "needs_clarification"
            and not prediction.get("intents")
            and not prediction.get("raw_intents")
            and not prediction.get("blocked_intents")
        ):
            import re

            normalized_request = " ".join(
                english.casefold().strip().rstrip(".!").split()
            )

            if re.fullmatch(
                r"(?:i need|i want|i would like|"
                r"i want to book|i would like to book)"
                r"\s+(?:a|an)\s+"
                r"(?:chest ct scan|thoracic ct scan|"
                r"ct scan of (?:my|the) chest|"
                r"ct scan of the thorax)",
                normalized_request
            ):
                canonical = "I want to book a chest CT scan"
                candidate = self.classifier.predict(canonical)

                if (
                    candidate.get("intents") == ["book_appointment"]
                    and candidate.get("status") == "confirmation_required"
                    and not candidate.get("blocked_intents")
                ):
                    prediction = candidate
                    english = canonical
                    result["normalized_text"] = canonical
                    result["qualification_source"] = (
                        "controlled_english_terminology"
                    )

        if (
            getattr(self, "_ivr_booking_context", False)
            and language == "fr"
            and prediction.get("status") == "needs_clarification"
            and not prediction.get("intents")
            and not prediction.get("raw_intents")
            and not prediction.get("blocked_intents")
            and is_exact_catalogue_exam(text)
        ):
            prediction = {
                **prediction,
                "intents": ["book_appointment"],
                "status": "confirmation_required",
                "requires_confirmation": True,
                "automatic_action_allowed": False,
                "booking_authorized": False
            }

            result["qualification_source"] = "ivr_booking_context"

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

        from src.ivr.administrative_faq_guard import (
            detect_administrative_faq
        )

        faq_id = detect_administrative_faq(text)

        if faq_id:
            canonical_questions = {
                "FAQ003": "How can I book an appointment?",
                "FAQ004": "How can I cancel an appointment?",
                "FAQ007": "Can I choose my appointment date?",
                "FAQ009": "How can I reschedule my appointment?"
            }

            return finish(
                intents=["ask_information"],
                status="classified",
                normalized_text=canonical_questions[faq_id],
                requires_confirmation=False,
                reason="administrative_information_rule",
                administrative_faq_id=faq_id
            )

        return finish(
            intents=intents,
            status=prediction["status"],
            requires_confirmation=prediction.get(
                "requires_confirmation", False
            ),
            reason="classification_completed"
        )

