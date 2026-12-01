
from src.stt.whisper_engine import WhisperEngine


def main():
    print("\n=== TEST DU MOTEUR WHISPER ===\n")

    engine = WhisperEngine(model_size="tiny")

    print("\nWhisper est prêt pour la transcription.")
    print("Modèle : tiny multilingue")
    print("Exécution : CPU")
    print("Quantification : INT8")


if __name__ == "__main__":
    main()
