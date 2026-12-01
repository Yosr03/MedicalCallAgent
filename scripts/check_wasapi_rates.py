
import sounddevice as sd

device_id = 9

device = sd.query_devices(device_id)

print("\n=== FREQUENCES MICROPHONE WASAPI ===")
print("Microphone :", device["name"])
print("Fréquence annoncée :", device["default_samplerate"])

for sample_rate in [16000, 32000, 44100, 48000]:
    try:
        sd.check_input_settings(
            device=device_id,
            channels=1,
            samplerate=sample_rate,
            dtype="float32",
        )
        print(f"{sample_rate} Hz : COMPATIBLE")
    except sd.PortAudioError as error:
        print(f"{sample_rate} Hz : NON COMPATIBLE")
        print("  ", error)
