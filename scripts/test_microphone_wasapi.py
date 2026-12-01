
import sounddevice as sd
import soundfile as sf
import numpy as np

DEVICE_ID = 9
SAMPLE_RATE = 48000
DURATION = 6

print("\n=== TEST MICROPHONE WASAPI ===")
print("Microphone :", sd.query_devices(DEVICE_ID)["name"])

input("\nAppuyez sur Entrée pour commencer...")

print("\nEnregistrement en cours, parlez maintenant !")

audio = sd.rec(
    int(DURATION * SAMPLE_RATE),
    samplerate=SAMPLE_RATE,
    channels=1,
    dtype="float32",
    device=DEVICE_ID,
)

sd.wait()

peak = np.max(np.abs(audio))
rms = np.sqrt(np.mean(audio ** 2))

print("\nAmplitude maximale :", round(float(peak), 4))
print("Volume RMS :", round(float(rms), 4))

sf.write(
    "data/audio/test_scanner_wasapi.wav",
    audio,
    SAMPLE_RATE,
)

print("Enregistrement terminé.")
print("Fichier : data/audio/test_microphone_wasapi.wav")
