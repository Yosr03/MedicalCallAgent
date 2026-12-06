import time
from threading import Lock


class HybridSTTEngine:

    def __init__(self):
        self.remote = None
        self.local = None
        self.lock = Lock()


    def warmup_local(self, audio_path):
        with self.lock:
            start = time.perf_counter()

            if self.local is None:
                from src.stt.whisper_engine import WhisperEngine
                self.local = WhisperEngine()

            initialization_ms = round(
                (time.perf_counter() - start) * 1000, 2
            )

            start = time.perf_counter()

            result = self.local.transcribe(
                audio_path, language="fr"
            )

            inference_ms = round(
                (time.perf_counter() - start) * 1000, 2
            )

            if not result.get("text", "").strip():
                raise RuntimeError("Empty STT warmup result")

            return {
                "initialization_ms": initialization_ms,
                "inference_ms": inference_ms
            }

    def transcribe(self, audio_path, language=None):

        start = time.perf_counter()

        with self.lock:

            try:
                if self.remote is None:
                    from src.stt.groq_engine import GroqEngine
                    self.remote = GroqEngine()

                result = self.remote.transcribe(
                    audio_path,
                    language=language
                )

                confidence = float(
                    result.get("confidence") or 0.0
                )

                threshold = float(
                    result.get("confidence_threshold", 0.65)
                )

                detected = str(
                    result.get("language") or ""
                ).lower()

                text = str(
                    result.get("text") or ""
                ).strip()

                if not text:
                    raise ValueError("empty_remote_transcription")

                if confidence < threshold:
                    raise ValueError("low_remote_confidence")

                if detected not in {
                    "fr", "en", "ar", "arabizi"
                }:
                    raise ValueError("unsupported_remote_language")

                if (
                    language in {"fr", "en"}
                    and detected != language
                ):
                    raise ValueError("remote_language_mismatch")

                result["fallback_used"] = False
                return result

            except Exception as exc:

                known_reasons = {
                    "empty_remote_transcription",
                    "low_remote_confidence",
                    "unsupported_remote_language",
                    "remote_language_mismatch"
                }

                fallback_reason = (
                    str(exc)
                    if isinstance(exc, ValueError)
                    and str(exc) in known_reasons
                    else type(exc).__name__
                )

                remote_elapsed_ms = round(
                    (time.perf_counter() - start) * 1000,
                    2
                )

                print(
                    "[STT FALLBACK]",
                    fallback_reason,
                    "remote_ms=", remote_elapsed_ms
                )

                if self.local is None:
                    from src.stt.whisper_engine import WhisperEngine
                    self.local = WhisperEngine()

                result = self.local.transcribe(
                    audio_path,
                    language=language
                )

                result["engine"] = "whisper_base_local"
                result["confidence_threshold"] = 0.45
                result["fallback_used"] = True
                result["fallback_reason"] = fallback_reason
                result["remote_elapsed_ms"] = remote_elapsed_ms

                result["transcription_seconds"] = round(
                    time.perf_counter() - start, 3
                )

                return result
