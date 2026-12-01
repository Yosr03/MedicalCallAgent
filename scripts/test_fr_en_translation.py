import time
import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

MODEL_NAME = "Helsinki-NLP/opus-mt-fr-en"

print("=== CHARGEMENT DU MODELE DE TRADUCTION ===")

start = time.perf_counter()

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_NAME)
model.eval()

print("Chargement :", round(time.perf_counter() - start, 2), "s")
print("Device :", next(model.parameters()).device)

sentences = [
    "Je voudrais prendre un rendez-vous pour une IRM du genou.",
    "Je souhaite annuler mon rendez-vous de demain.",
    "Quels documents dois-je apporter pour mon scanner ?",
    "Je n'arrive plus à respirer."
]

print("\n=== TRADUCTION FRANCAIS VERS ANGLAIS ===")

for sentence in sentences:
    inputs = tokenizer(
        sentence,
        return_tensors="pt",
        truncation=True,
        max_length=128
    )

    start = time.perf_counter()

    with torch.inference_mode():
        output = model.generate(
            **inputs,
            max_new_tokens=100,
            num_beams=1
        )

    translation = tokenizer.decode(
        output[0],
        skip_special_tokens=True
    )

    elapsed = time.perf_counter() - start

    print("\nFR :", sentence)
    print("EN :", translation)
    print("Temps :", round(elapsed, 3), "s")
