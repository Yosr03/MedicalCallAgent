import sys
import importlib.util
import platform

print("=== ENVIRONNEMENT ===")
print("Python :", sys.version.split()[0])
print("Systeme :", platform.system())
print("Architecture :", platform.machine())

print("\n=== BIBLIOTHEQUES ===")

modules = [
    "torch",
    "transformers",
    "sentencepiece",
    "tokenizers",
    "safetensors",
    "whisper",
    "faster_whisper",
    "sklearn",
    "sounddevice",
    "soundfile",
]

for module in modules:
    installed = importlib.util.find_spec(module) is not None
    print(
        module,
        ":",
        "INSTALLE" if installed else "ABSENT"
    )

print("\n=== ACCELERATION ===")

if importlib.util.find_spec("torch"):
    import torch
    print("Torch :", torch.__version__)
    print("CUDA disponible :", torch.cuda.is_available())
    if torch.cuda.is_available():
        print("GPU :", torch.cuda.get_device_name(0))
else:
    print("PyTorch absent")

print("\nDiagnostic termine. Aucun fichier modifie.")
