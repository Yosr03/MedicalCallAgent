
from src.tts.piper_engine import PiperEngine


def main():
    print("\n=== PREMIER TEST TEXT-TO-SPEECH ===\n")

    engine = PiperEngine()

    message = (
        "Bonjour, bienvenue dans notre centre "
        "d'imagerie médicale. "
        "Quel examen souhaitez-vous réaliser ?"
    )

    print("Texte :", message)

    result = engine.synthesize(
        message,
        "data/audio/agent_welcome.wav"
    )

    print("\n=== RESULTATS ===")
    print("Fichier audio :", result["audio_path"])
    print(
        "Temps de synthèse :",
        result["synthesis_seconds"],
        "secondes"
    )


if __name__ == "__main__":
    main()
