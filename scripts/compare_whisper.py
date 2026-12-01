
from pathlib import Path

from src.stt.whisper_engine import WhisperEngine


AUDIO_PATH = Path("data/audio/test_patient_normalized.wav")

def main():
    if not AUDIO_PATH.exists():
        print("Fichier audio introuvable.")
        return

    print("\n=== COMPARAISON WHISPER ===")

    for model_size in ["tiny", "base"]:
        print(f"\n--- MODELE : {model_size.upper()} ---")

        engine = WhisperEngine(model_size=model_size)

        result = engine.transcribe(
            str(AUDIO_PATH),
            language="fr"
        )

        print("Texte reconnu :", result["text"])
        print(
            "Temps de transcription :",
            result["transcription_seconds"],
            "secondes"
        )


if __name__ == "__main__":
    main()
