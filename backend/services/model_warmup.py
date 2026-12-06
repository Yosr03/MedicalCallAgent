
import logging
from time import perf_counter

logger = logging.getLogger("uvicorn.error")


def _warmup_models_existing():
    from src.multilingual.multilingual_pipeline import (
        MultilingualPipeline
    )
    from src.frustration.neural_detector import (
        NeuralFrustrationDetector
    )
    from src.exam_matching.catalogue_cache import (
        load_catalogue
    )
    from src.exam_matching.rules_cache import (
        load_laterality_rules
    )
    from src.exam_matching.confusable_checker import (
        load_confusable_pairs
    )
    from src.exam_matching.decision import decide_match

    start = perf_counter()
    timings = {}

    def measure(name, action):
        step = perf_counter()
        result = action()

        timings[name] = round(
            (perf_counter() - step) * 1000, 2
        )

        logger.info(
            "[WARMUP] %s: %.2f ms",
            name,
            timings[name]
        )

        return result

    pipeline = measure(
        "multilingual_initialization",
        MultilingualPipeline
    )

    samples = [
        (
            "fr",
            "Je voudrais prendre rendez-vous pour une IRM du genou droit."
        ),
        (
            "en",
            "I would like to book a brain MRI."
        ),
        (
            "arabizi",
            "Nheb na3mel IRM lel rokba limin."
        ),
    ]

    for language, phrase in samples:

        result = measure(
            "pipeline_" + language,
            lambda phrase=phrase: pipeline.process(phrase)
        )

        if result.get("language") != language:
            raise RuntimeError(
                "Warmup language mismatch: " + language
            )

        if result.get("booking_authorized") is not False:
            raise RuntimeError(
                "Unsafe warmup result"
            )

    detector = measure(
        "frustration_initialization",
        NeuralFrustrationDetector
    )

    frustration = measure(
        "frustration_inference",
        lambda: detector.predict("Merci pour votre aide.")
    )

    if frustration.get("status") != "success":
        raise RuntimeError("Frustration warmup failed")

    catalogue = measure(
        "exam_catalogue",
        load_catalogue
    )

    measure(
        "laterality_rules",
        load_laterality_rules
    )

    measure(
        "confusable_pairs",
        load_confusable_pairs
    )

    decision = measure(
        "exam_matching",
        lambda: decide_match("echographie de la thyroide")
    )

    if decision.get("status") != "matched":
        raise RuntimeError("Exam matching warmup failed")

    if decision.get("exam", {}).get("exam_id") != "EX009":
        raise RuntimeError("Unexpected warmup exam")

    if decision.get("booking_authorized") is not False:
        raise RuntimeError("Unsafe matching result")


    # STEP112_TRANSLATION_RAG_WARMUP
    from src.multilingual.translator import MedicalTranslator
    from src.rag.guarded_faq_retriever import GuardedFAQRetriever

    translator = MedicalTranslator()

    translation = measure(
        "explicit_fr_en_translation",
        lambda: translator.translate_to_english(
            "Quels sont vos horaires d'ouverture ?",
            "fr"
        )
    )

    if (
        translation.get("status") != "translated"
        or not translation.get("translated")
    ):
        raise RuntimeError("French translation warmup failed")

    faq_retriever = measure(
        "faq_retriever_initialization",
        GuardedFAQRetriever
    )

    faq_samples = [
        ("FAQ001", "Quels sont vos horaires d'ouverture ?"),
        ("FAQ006", "What types of examinations do you offer?")
    ]

    for faq_id, question in faq_samples:

        faq = measure(
            "faq_warmup_" + faq_id,
            lambda question=question: faq_retriever.retrieve(question)
        )

        if (
            faq.get("status") != "answered"
            or faq.get("source") != faq_id
            or faq.get("booking_authorized")
            or faq.get("automatic_action_allowed")
        ):
            raise RuntimeError("Unsafe FAQ warmup: " + faq_id)

    total_ms = round(
        (perf_counter() - start) * 1000, 2
    )

    logger.info(
        "[WARMUP] READY | exams=%s | total_ms=%.2f",
        len(catalogue),
        total_ms
    )

    return {
        "status": "ready",
        "catalogue_size": len(catalogue),
        "total_ms": total_ms,
        "timings_ms": timings,
    }


def _warmup_models_before_stt():
    from backend.services.call_manager import call_manager
    from src.tts.elevenlabs_engine import HybridTTSEngine

    result = _warmup_models_existing()

    from src.multilingual.english_exam_adapter import (
        EnglishExamAdapter
    )

    step = perf_counter()

    adapter = EnglishExamAdapter()

    translated = adapter.translate(
        "I would like to book a chest CT scan tomorrow."
    )

    if not isinstance(translated, str) or not translated.strip():
        raise RuntimeError("EN-FR warmup returned empty translation")

    translation_ms = round(
        (perf_counter() - step) * 1000, 2
    )

    result["timings_ms"]["english_exam_adapter"] = translation_ms

    print(
        "[EN-FR WARMUP READY]",
        "ms=", translation_ms
    )

    with call_manager.lock:

        if call_manager.tts is None:
            call_manager.tts = HybridTTSEngine()

        tts = call_manager.tts

    try:
        timings = tts.warmup()

        print(
            "[TTS WARMUP READY]",
            "fr_ms=", timings["fr"],
            "en_ms=", timings["en"]
        )

    except Exception as error:

        print(
            "[TTS WARMUP DEGRADED]",
            type(error).__name__
        )

    return result


def warmup_models():
    from pathlib import Path
    from backend.services.call_manager import call_manager
    from src.stt.hybrid_engine import HybridSTTEngine

    result = _warmup_models_before_stt()

    sample = Path(
        "data/audio/stt_evaluation_fr_en/FR01.wav"
    )

    if not sample.is_file():
        raise RuntimeError("Missing synthetic STT warmup audio")

    with call_manager.lock:

        if call_manager.stt is None:
            call_manager.stt = HybridSTTEngine()

        engine = call_manager.stt

    timings = engine.warmup_local(sample)

    result.setdefault("timings_ms", {})[
        "stt_local_initialization"
    ] = timings["initialization_ms"]

    result["timings_ms"][
        "stt_local_inference"
    ] = timings["inference_ms"]

    print(
        "[STT WARMUP READY]",
        "initialization_ms=", timings["initialization_ms"],
        "inference_ms=", timings["inference_ms"],
        flush=True
    )

    return result
