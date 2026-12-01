
from src.tts.piper_engine import PiperEngine


def main():
    print("\n=== TEST DE REPONSE VOCALE ===")

    engine = PiperEngine()

    result = engine.speak(
        "Bonjour, bienvenue dans notre centre "
        "d'imagerie médicale.",
        "data/audio/test_playback.wav"
    )

    print(
        "Temps de synthèse :",
        result["synthesis_seconds"],
        "secondes"
    )
    print("Lecture terminée.")


if __name__ == "__main__":
    main()
