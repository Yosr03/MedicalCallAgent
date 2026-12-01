
import numpy as np
import soundfile as sf

audio_path = "data/audio/test_patient.wav"

audio, sample_rate = sf.read(audio_path)

duration = len(audio) / sample_rate

peak = np.max(np.abs(audio))
rms = np.sqrt(np.mean(audio ** 2))

print("\n=== DIAGNOSTIC AUDIO ===")
print("Fréquence :", sample_rate, "Hz")
print("Durée :", round(duration, 2), "secondes")
print("Amplitude maximale :", round(float(peak), 4))
print("Volume RMS :", round(float(rms), 4))

if peak < 0.05:
    print("Attention : signal très faible.")
elif peak >= 0.99:
    print("Attention : risque de saturation.")
else:
    print("Amplitude maximale dans une plage exploitable.")

if rms < 0.01:
    print("Attention : niveau sonore moyen faible.")
