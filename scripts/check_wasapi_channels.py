
import sounddevice as sd

print("\n=== RECHERCHE MICROPHONE WASAPI ===")

devices = sd.query_devices()
hostapis = sd.query_hostapis()

microphones = []

for index, device in enumerate(devices):
    hostapi_name = hostapis[device["hostapi"]]["name"]

    if (
        "WASAPI" in hostapi_name
        and device["max_input_channels"] > 0
    ):
        microphones.append(index)

        print("\nID :", index)
        print("Nom :", device["name"])
        print("Interface :", hostapi_name)
        print("Canaux :", device["max_input_channels"])
        print("Fréquence :", device["default_samplerate"])

        for channels in [1, 2]:
            try:
                sd.check_input_settings(
                    device=index,
                    samplerate=48000,
                    channels=channels,
                    dtype="float32",
                )
                print(f"{channels} canal(aux) : COMPATIBLE")
            except sd.PortAudioError:
                print(f"{channels} canal(aux) : NON COMPATIBLE")

if not microphones:
    print("\nAucun microphone WASAPI disponible.")
