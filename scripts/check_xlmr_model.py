import torch
from transformers import AutoConfig, AutoTokenizer

model_name = "papluca/xlm-roberta-base-language-detection"

print("=== VERIFICATION XLM-ROBERTA ===")
print("PyTorch :", torch.__version__)

config = AutoConfig.from_pretrained(model_name)
tokenizer = AutoTokenizer.from_pretrained(model_name)

print("Architecture :", config.model_type)
print("Nombre de classes :", config.num_labels)
print("Langues disponibles :", list(config.label2id.keys()))

examples = [
    "Je veux prendre rendez-vous pour une IRM.",
    "I want to book an MRI appointment.",
    "Nheb nekhou rendez-vous bech naamel IRM."
]

for sentence in examples:
    tokens = tokenizer(
        sentence,
        truncation=True,
        max_length=64
    )
    print("\nPhrase :", sentence)
    print("Nombre de tokens :", len(tokens["input_ids"]))

print("\nVerification terminee.")
