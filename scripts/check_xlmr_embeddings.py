import time
import torch
from transformers import AutoTokenizer, AutoModel

model_name = "papluca/xlm-roberta-base-language-detection"

print("=== CHARGEMENT XLM-ROBERTA ===")

start = time.perf_counter()

tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModel.from_pretrained(model_name)
model.eval()

print("Chargement :", round(time.perf_counter() - start, 2), "s")
print("Device :", next(model.parameters()).device)
print("Dimension cachee :", model.config.hidden_size)

examples = [
    "Je veux prendre rendez-vous pour une IRM.",
    "I would like to book an MRI appointment.",
    "Nheb nekhou rendez-vous bech naamel IRM."
]

print("\n=== EXTRACTION DES EMBEDDINGS ===")

with torch.inference_mode():
    inputs = tokenizer(
        examples,
        padding=True,
        truncation=True,
        max_length=64,
        return_tensors="pt"
    )

    start = time.perf_counter()
    outputs = model(**inputs)

    mask = inputs["attention_mask"].unsqueeze(-1)

    embeddings = (
        (outputs.last_hidden_state * mask).sum(dim=1)
        / mask.sum(dim=1).clamp(min=1)
    )

    elapsed = time.perf_counter() - start

print("Forme des embeddings :", tuple(embeddings.shape))
print("Temps pour 3 phrases :", round(elapsed, 3), "s")
print("Valeurs finies :", bool(torch.isfinite(embeddings).all()))
