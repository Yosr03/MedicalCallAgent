
from pathlib import Path

import sounddevice as sd
import soundfile as sf


SAMPLE_RATE = 16000
DURATION = 3
OUTPUT_PATH = Path("data/audio/confirmation_patient.wav")

def main():
    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    print("\n=== ENREGISTREMENT PATIENT ===")
    print("Préparez-vous à parler.")
    input("Appuyez sur Entrée pour commencer...")

    print("\nEnregistrement en cours : 6 secondes")

    audio = sd.rec(
        int(DURATION * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
    )

    sd.wait()

    sf.write(
        str(OUTPUT_PATH),
        audio,
        SAMPLE_RATE,
    )

    print("\nEnregistrement terminé.")
    print("Fichier :", OUTPUT_PATH)


if __name__ == "__main__":
    main()
