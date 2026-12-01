
import numpy as np
import soundfile as sf

source = "data/audio/test_patient.wav"
destination = "data/audio/test_patient_normalized.wav"

audio, sr = sf.read(source)

peak = np.max(np.abs(audio))

if peak > 0:
    audio = audio * (0.8 / peak)

sf.write(destination, audio, sr)

print("Audio normalisé :", destination)
