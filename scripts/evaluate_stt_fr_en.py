from pathlib import Path
from datetime import datetime
from time import perf_counter
import csv
import json
import re
import unicodedata
import statistics

import sounddevice as sd
import soundfile as sf
import numpy as np

root = Path("data/audio/stt_evaluation_fr_en")
root.mkdir(parents=True, exist_ok=True)

cases = [
    ("FR01", "fr", "Je voudrais prendre un rendez-vous pour une IRM du genou droit."),
    ("FR02", "fr", "Je souhaite faire un scanner thoracique."),
    ("FR03", "fr", "Je voudrais une echographie abdominale."),
    ("FR04", "fr", "Je veux modifier mon rendez-vous."),
    ("FR05", "fr", "Je souhaite annuler mon rendez-vous."),
    ("FR06", "fr", "Quels sont vos horaires d'ouverture ?"),
    ("FR07", "fr", "Ou se trouve votre centre ?"),
    ("FR08", "fr", "Je voudrais une IRM cerebrale."),
    ("FR09", "fr", "Je confirme mon rendez-vous."),
    ("FR10", "fr", "Non, je ne souhaite pas faire cet examen."),
    ("FR11", "fr", "Je n'arrive pas a respirer."),
    ("FR12", "fr", "Je voudrais parler a une secretaire."),

    ("EN01", "en", "I need a chest CT scan."),
    ("EN02", "en", "I need a CT scan of my chest."),
    ("EN03", "en", "I want a thoracic CT scan."),
    ("EN04", "en", "I would like to book a brain MRI."),
    ("EN05", "en", "I need an MRI of my right knee."),
    ("EN06", "en", "I need an abdominal ultrasound."),
    ("EN07", "en", "I want to cancel my appointment."),
    ("EN08", "en", "What are your opening hours?"),
    ("EN09", "en", "Yes, I confirm my appointment."),
    ("EN10", "en", "No, I do not want this examination."),
    ("EN11", "en", "I cannot breathe."),
    ("EN12", "en", "I would like to speak to a receptionist.")
]

manifest = root / "manifest.csv"

print("\n===== 1. AUDIO CORPUS =====")
print("24 simulated sentences: 12 FR + 12 EN")
print("Read each sentence exactly as displayed.")
print("No real patient information.")

speaker = input(
    "Anonymous speaker code (S01, S02 or S03): "
).strip().upper()

if not re.fullmatch(r"S0[1-3]", speaker):
    raise ValueError("Use S01, S02 or S03.")

existing = {}

if manifest.exists():
    with manifest.open(encoding="utf-8-sig") as f:
        existing = {
            row["id"]: row
            for row in csv.DictReader(f)
        }

def save_manifest():
    with manifest.open(
        "w", encoding="utf-8-sig", newline=""
    ) as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "id", "language", "reference",
                "audio", "speaker", "duration_seconds"
            ]
        )
        writer.writeheader()
        writer.writerows(existing.values())

print("\n===== 2. MICROPHONE RECORDING =====")

for case_id, language, reference in cases:

    path = root / f"{case_id}.wav"

    if (
        case_id in existing
        and path.exists()
        and existing[case_id]["reference"] == reference
    ):
        print("ALREADY RECORDED:", case_id)
        continue

    print("\n" + "=" * 60)
    print(case_id, "|", language.upper())
    print("READ:", reference)

    while True:

        action = input(
            "ENTER = record | s = skip | q = stop: "
        ).strip().lower()

        if action == "q":
            save_manifest()
            print("Progress saved. Run again to resume.")
            raise SystemExit(0)

        if action == "s":
            break

        chunks = []

        def callback(indata, frames, time_info, status):
            chunks.append(indata.copy())

        print("RECORDING... Read the sentence.")

        with sd.InputStream(
            samplerate=16000,
            channels=1,
            dtype="float32",
            callback=callback
        ):
            input("Press ENTER when finished speaking.")

        if not chunks:
            print("Empty recording. Retry.")
            continue

        audio = np.concatenate(chunks, axis=0)
        duration = len(audio) / 16000

        if duration < 0.3:
            print("Recording too short. Retry.")
            continue

        sf.write(
            str(path),
            audio,
            16000,
            subtype="PCM_16"
        )

        print("Duration:", round(duration, 2), "s")

        print("Playing recording for verification...")
        sd.play(audio, 16000)
        sd.wait()

        confirm = input(
            "Recording matches reference? y/n: "
        ).strip().lower()

        if confirm != "y":
            path.unlink(missing_ok=True)
            continue

        existing[case_id] = {
            "id": case_id,
            "language": language,
            "reference": reference,
            "audio": path.name,
            "speaker": speaker,
            "duration_seconds": round(duration, 3)
        }

        save_manifest()
        print("SAVED:", path)
        break

valid = [
    row for row in existing.values()
    if (root / row["audio"]).exists()
]

print("\nCORPUS SIZE:", len(valid))

if len(valid) != 24:
    print("Corpus incomplete. Resume before benchmarking.")
    raise SystemExit(0)

print("\n===== 3. INITIALIZE BOTH STT ENGINES =====")

from src.stt.whisper_engine import WhisperEngine
from src.stt.groq_engine import GroqEngine

engines = {}
initialization = {}

for name, factory in [
    ("whisper_base_local", WhisperEngine),
    ("groq_large_v3_turbo", GroqEngine)
]:
    start = perf_counter()

    try:
        engines[name] = factory()
        initialization[name] = {
            "status": "ready",
            "seconds": round(perf_counter() - start, 3)
        }
    except Exception as exc:
        initialization[name] = {
            "status": "failed",
            "error_type": type(exc).__name__
        }

print(json.dumps(initialization, indent=2))

def normalize(text):
    text = unicodedata.normalize(
        "NFKD", str(text).casefold()
    )
    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
    )
    return re.findall(r"\w+", text)

def edit_distance(reference, hypothesis):
    previous = list(range(len(hypothesis) + 1))

    for i, word in enumerate(reference, 1):
        current = [i]

        for j, predicted in enumerate(hypothesis, 1):
            current.append(min(
                previous[j] + 1,
                current[j - 1] + 1,
                previous[j - 1] + (word != predicted)
            ))

        previous = current

    return previous[-1]

stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
output = Path("reports") / f"final_stt_wer_{stamp}"
output.mkdir(parents=True)

results = []

print("\n===== 4. COMPARATIVE STT BENCHMARK =====")
print("Language detection: automatic")
print("Identical audio files for both engines")

for row in valid:

    reference = normalize(row["reference"])

    for name in initialization:

        record = {
            **row,
            "engine": name,
            "reference_words": len(reference)
        }

        start = perf_counter()

        try:
            if name not in engines:
                raise RuntimeError("Engine unavailable")

            result = engines[name].transcribe(
                str(root / row["audio"]),
                language=None
            )

            hypothesis = result.get("text", "")
            errors = edit_distance(
                reference,
                normalize(hypothesis)
            )

            record.update({
                "status": "success",
                "hypothesis": hypothesis,
                "detected_language": result.get("language"),
                "confidence": result.get("confidence"),
                "word_errors": errors,
                "wer_percent": round(
                    100 * errors / len(reference), 2
                ),
                "latency_ms": round(
                    (perf_counter() - start) * 1000, 2
                )
            })

        except Exception as exc:

            record.update({
                "status": "error",
                "error_type": type(exc).__name__,
                "latency_ms": round(
                    (perf_counter() - start) * 1000, 2
                )
            })

        results.append(record)

        print(json.dumps(
            record, ensure_ascii=False
        ))

        (output / "results.json").write_text(
            json.dumps(
                results,
                indent=2,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

print("\n===== 5. FINAL METRICS =====")

summary = []

for engine in initialization:

    for language in ["fr", "en", "all"]:

        subset = [
            r for r in results
            if r["engine"] == engine
            and (
                language == "all"
                or r["language"] == language
            )
        ]

        successful = [
            r for r in subset
            if r["status"] == "success"
        ]

        words = sum(
            r["reference_words"]
            for r in successful
        )

        errors = sum(
            r["word_errors"]
            for r in successful
        )

        complete = len(successful) == len(subset)

        summary.append({
            "engine": engine,
            "language": language,
            "total_audio": len(subset),
            "successful_audio": len(successful),
            "failed_audio": len(subset) - len(successful),
            "complete": complete,
            "wer_percent": (
                round(100 * errors / words, 2)
                if words else None
            ),
            "mean_latency_ms": (
                round(statistics.mean(
                    r["latency_ms"]
                    for r in successful
                ), 2)
                if successful else None
            ),
            "max_latency_ms": (
                max(
                    r["latency_ms"]
                    for r in successful
                )
                if successful else None
            ),
            "language_accuracy_percent": (
                round(100 * sum(
                    r["detected_language"] == r["language"]
                    for r in successful
                ) / len(successful), 2)
                if successful else None
            )
        })

final = {
    "audio_count": len(valid),
    "initialization": initialization,
    "metrics": summary,
    "normalization": "lowercase, accents and punctuation removed",
    "language_mode": "automatic",
    "full_comparison": all(
        r["status"] == "success"
        for r in results
    )
}

text = json.dumps(
    final, indent=2, ensure_ascii=False
)

(output / "metrics.json").write_text(
    text, encoding="utf-8"
)

print(text)

print("\nREPORT:", output.resolve())
print("MANIFEST:", manifest.resolve())
print("SOURCE MODIFICATIONS: NONE")
print("DATABASE MODIFICATIONS: NONE")
print("COMMIT: NONE")
print("PUSH: NONE")
