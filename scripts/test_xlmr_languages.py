import time
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

MODEL = "papluca/xlm-roberta-base-language-detection"

print("=== CHARGEMENT XLM-ROBERTA ===")
start = time.perf_counter()

tokenizer = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForSequenceClassification.from_pretrained(MODEL)
model.eval()

print("Temps de chargement :", round(time.perf_counter() - start, 2), "s")

examples = [
    ("Francais", "Je voudrais prendre un rendez-vous pour une IRM du genou."),
    ("Anglais", "I would like to book an MRI appointment for my knee."),
    ("Arabizi", "Nheb nekhou rendez-vous bech naamel IRM lel rokba."),
    ("Arabizi", "Aslema, nheb naamel scanner ghodwa."),
    ("Arabizi", "3andi rendez-vous w nheb nbaddlou.")
]

print("\n=== PREDICTIONS ===")

for expected, sentence in examples:
    inputs = tokenizer(
        sentence,
        return_tensors="pt",
        truncation=True,
        max_length=128
    )

    start = time.perf_counter()

    with torch.inference_mode():
        logits = model(**inputs).logits
        probabilities = torch.softmax(logits, dim=-1)

    latency_ms = (time.perf_counter() - start) * 1000

    top = torch.topk(probabilities[0], k=3)

    print("\nPhrase :", sentence)
    print("Langue attendue :", expected)

    for index, score in zip(top.indices.tolist(), top.values.tolist()):
        print(
            model.config.id2label[index],
            ":",
            round(score * 100, 2),
            "%"
        )

    print("Latence :", round(latency_ms, 1), "ms")

print("\nTest termine.")
