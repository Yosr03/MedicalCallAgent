
from pathlib import Path

from src.stt.whisper_engine import WhisperEngine


def main():
    print("\n=== PREMIER TEST SPEECH-TO-TEXT ===\n")

    audio_path = Path("data/audio/test_patient.wav")

    if not audio_path.exists():
        print("Erreur : fichier audio introuvable.")
        return

    engine = WhisperEngine(model_size="tiny")

    print("\nTranscription en cours...")

    result = engine.transcribe(
        str(audio_path),
        language="fr"
    )

    print("\n=== RESULTATS ===")
    print("Texte reconnu :", result["text"])
    print("Langue :", result["language"])
    print(
        "Temps de transcription :",
        result["transcription_seconds"],
        "secondes"
    )


if __name__ == "__main__":
    main()
