
import time
from faster_whisper import WhisperModel

AUDIO_PATH = "data/audio/test_scanner_wasapi.wav"

print("\n=== TEST WHISPER SMALL AVEC CONTEXTE ===")

model = WhisperModel(
    "small",
    device="cpu",
    compute_type="int8",
)

contexts = {
    "sans_contexte": None,
    "contexte_medical": (
        "Conversation en français dans un centre "
        "d'imagerie médicale. "
        "Examens : IRM, scanner, radiographie, "
        "échographie, mammographie. "
        "Régions : genou, épaule, cerveau, thorax."
    ),
}

for name, prompt in contexts.items():
    print(f"\n--- {name} ---")

    start = time.perf_counter()

    segments, info = model.transcribe(
        AUDIO_PATH,
        language="fr",
        beam_size=5,
        initial_prompt=prompt,
        condition_on_previous_text=False,
        vad_filter=False,
    )

    text = " ".join(
        segment.text.strip()
        for segment in segments
    ).strip()

    elapsed = time.perf_counter() - start

    print("Transcription :", text)
    print("Temps :", round(elapsed, 3), "secondes")
