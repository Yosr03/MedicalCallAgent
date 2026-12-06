import json
import time
import wave
import urllib.request
from pathlib import Path
from threading import RLock

from dotenv import dotenv_values


class ElevenLabsEngine:

    def __init__(self):
        config = dotenv_values(".env")

        self.api_key = config.get("ELEVENLABS_API_KEY")
        self.model_id = config.get(
            "ELEVENLABS_MODEL_ID",
            "eleven_flash_v2_5"
        )
        self.voice_id = config.get(
            "ELEVENLABS_VOICE_ID",
            "EXAVITQu4vr4xnSDxMaL"
        )

        if not self.api_key:
            raise ValueError("ElevenLabs configuration missing")

    def _request(self, text):

        url = (
            "https://api.elevenlabs.io/v1/text-to-speech/"
            + self.voice_id
            + "?output_format=pcm_24000"
        )

        payload = {
            "text": text,
            "model_id": self.model_id,
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.8
            }
        }

        request = urllib.request.Request(
            url,
            data=json.dumps(
                payload,
                ensure_ascii=False
            ).encode("utf-8"),
            headers={
                "xi-api-key": self.api_key,
                "Content-Type": "application/json",
                "Accept": "application/octet-stream"
            },
            method="POST"
        )

        with urllib.request.urlopen(
            request, timeout=3
        ) as response:

            content_type = response.headers.get(
                "Content-Type", ""
            ).lower()

            if "json" in content_type or "mpeg" in content_type:
                raise ValueError("Unexpected audio format")

            return response.read()

    def synthesize(self, text, output_path, language="fr"):

        if language not in {"fr", "en", "arabizi"}:
            raise ValueError("Unsupported language")

        if not isinstance(text, str) or not text.strip():
            raise ValueError("Empty response")

        start = time.perf_counter()

        pcm = self._request(text)

        if len(pcm) < 1000 or len(pcm) % 2:
            raise ValueError("Invalid PCM audio")

        output_path = Path(output_path)
        output_path.parent.mkdir(
            parents=True, exist_ok=True
        )

        with wave.open(str(output_path), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(24000)
            f.writeframes(pcm)

        return {
            "audio_path": str(output_path),
            "language": language,
            "engine": "elevenlabs",
            "synthesis_seconds": round(
                time.perf_counter() - start, 3
            )
        }


class HybridTTSEngine:

    def __init__(self):
        self.primary = None
        self.fallback = None
        self.lock = RLock()

    def _get_elevenlabs(self):
        if self.primary is None:
            self.primary = ElevenLabsEngine()
        return self.primary

    def _get_piper(self):
        if self.fallback is None:
            from src.tts.piper_engine import PiperEngine
            self.fallback = PiperEngine()
        return self.fallback

    def warmup(self):
        from tempfile import TemporaryDirectory

        timings = {}

        with self.lock:
            with TemporaryDirectory() as directory:

                for language, text in [
                    ("fr", "Bonjour."),
                    ("en", "Hello.")
                ]:

                    start = time.perf_counter()

                    path = Path(directory) / (
                        language + ".wav"
                    )

                    self._get_piper().synthesize(
                        text,
                        path,
                        language=language
                    )

                    with wave.open(str(path), "rb") as audio:
                        if audio.getnframes() <= 0:
                            raise ValueError("Empty warmup audio")

                    timings[language] = round(
                        (time.perf_counter() - start) * 1000,
                        2
                    )

        return timings

    def _synthesize_uncached(self, text, output_path, language="fr"):

        if language not in {"fr", "en", "arabizi"}:
            raise ValueError("Unsupported language")

        if not isinstance(text, str) or not text.strip():
            raise ValueError("Empty response")

        start = time.perf_counter()

        with self.lock:

            if language == "fr":
                preferred = "piper"
                alternative = "elevenlabs"

            elif language == "en":
                preferred = "elevenlabs"
                alternative = "piper"

            else:
                preferred = "elevenlabs"
                alternative = None

            engines = [preferred]

            if alternative is not None:
                engines.append(alternative)

            for index, engine in enumerate(engines):

                try:

                    active = (
                        self._get_piper()
                        if engine == "piper"
                        else self._get_elevenlabs()
                    )

                    result = active.synthesize(
                        text,
                        output_path,
                        language=language
                    )

                    with wave.open(
                        str(output_path), "rb"
                    ) as audio:

                        if audio.getnframes() <= 0:
                            raise ValueError("Empty audio")

                    result = dict(result)

                    result["engine"] = (
                        engine + "_fallback"
                        if index > 0
                        else engine
                    )

                    result["fallback_used"] = index > 0

                    result["synthesis_seconds"] = round(
                        time.perf_counter() - start,
                        3
                    )

                    print(
                        "[TTS ROUTING]",
                        "language=", language,
                        "engine=", result["engine"],
                        "seconds=", result["synthesis_seconds"]
                    )

                    return result

                except Exception as error:

                    Path(output_path).unlink(
                        missing_ok=True
                    )

                    print(
                        "[TTS FAILURE]",
                        "language=", language,
                        "engine=", engine,
                        "error=", type(error).__name__
                    )

                    if index == len(engines) - 1:

                        if language == "arabizi":
                            raise RuntimeError(
                                "Tunisian TTS unavailable"
                            ) from None

                        raise RuntimeError(
                            "All TTS engines failed"
                        ) from None


    def synthesize(self, *args, **kwargs):
        import inspect
        import time
        from pathlib import Path
        from threading import RLock
        from collections import OrderedDict

        start = time.perf_counter()

        bound = inspect.signature(
            self._synthesize_uncached
        ).bind(*args, **kwargs)

        bound.apply_defaults()

        values = bound.arguments

        text = values.get("text")
        language = values.get("language")

        output = None

        for name in (
            "output_path", "output_file",
            "output_wav", "wav_path"
        ):
            if values.get(name) is not None:
                output = values[name]
                break

        # Strict allowlist: no names, ages, appointment
        # dates, patient answers or medical information.
        fixed = {
            "Bonjour, bienvenue au centre d'imagerie "
            "m?dicale Imago Sant?. "
            "Comment puis-je vous aider aujourd'hui ?",

            "Hello, welcome to Imago Sante medical "
            "imaging centre. How can I help you today?",

            "Je n'ai pas bien compris. "
            "Pouvez-vous repeter votre demande ?",

            "I could not understand you. "
            "Could you repeat your request?",

            "Bien s?r, je vous ?coute.",

            "What information would you like?",

            "Which examination would you like to book?",

            "Au revoir et a bientot."
        }

        if (
            not isinstance(text, str)
            or text not in fixed
            or language not in {"fr", "en"}
            or output is None
        ):
            return self._synthesize_uncached(
                *args, **kwargs
            )

        if not hasattr(self, "_fixed_audio_cache"):
            self._fixed_audio_cache = OrderedDict()
            self._fixed_audio_lock = RLock()

        key = (language, text)
        path = Path(output)

        with self._fixed_audio_lock:

            cached = self._fixed_audio_cache.get(key)

            if cached is not None:
                audio, metadata = cached

                path.parent.mkdir(
                    parents=True, exist_ok=True
                )

                path.write_bytes(audio)

                self._fixed_audio_cache.move_to_end(key)

                result = dict(metadata)

                for name in (
                    "audio_path", "output_path",
                    "output_file", "wav_path"
                ):
                    if name in result:
                        result[name] = str(path)

                result["synthesis_seconds"] = round(
                    time.perf_counter() - start, 4
                )

                result["cache_hit"] = True

                print(
                    "[TTS CACHE HIT]",
                    "language=", language,
                    "ms=", round(
                        (time.perf_counter() - start)
                        * 1000, 2
                    ),
                    flush=True
                )

                return result

            result = self._synthesize_uncached(
                *args, **kwargs
            )

            if (
                isinstance(result, dict)
                and path.is_file()
                and not result.get("fallback_used")
            ):
                audio = path.read_bytes()

                if (
                    audio[:4] == b"RIFF"
                    and 44 < len(audio) <= 2_000_000
                ):
                    self._fixed_audio_cache[key] = (
                        audio, dict(result)
                    )

                    while len(self._fixed_audio_cache) > 16:
                        self._fixed_audio_cache.popitem(
                            last=False
                        )

                    print(
                        "[TTS CACHE STORE]",
                        "language=", language,
                        flush=True
                    )

            return result
