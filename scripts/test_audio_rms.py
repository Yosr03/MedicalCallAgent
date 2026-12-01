
import numpy as np
import soundfile as sf

source = "data/audio/live_request_trimmed.wav"
destination = "data/audio/live_request_rms.wav"

audio, sr = sf.read(source, dtype="float32")

# Mesurer le volume moyen
rms = np.sqrt(np.mean(audio ** 2))
peak = np.max(np.abs(audio))

print("RMS initial :", round(float(rms), 4))
print("Peak initial :", round(float(peak), 4))

# Viser un RMS de 0.08 sans dépasser un pic de 0.95
target_rms = 0.08

if rms > 0.001:
    gain_rms = target_rms / rms
    gain_peak = 0.95 / max(peak, 0.001)
    gain = min(gain_rms, gain_peak)

    audio = audio * gain

new_rms = np.sqrt(np.mean(audio ** 2))

sf.write(destination, audio, sr)

print("RMS final :", round(float(new_rms), 4))
print("Fichier créé :", destination)
