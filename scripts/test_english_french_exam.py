from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from src.exam_matching.decision import decide_match

MODEL_NAME = "Helsinki-NLP/opus-mt-en-fr"

print("=== CHARGEMENT DU TRADUCTEUR EN -> FR ===")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_NAME)
model.eval()

sentences = [
    "I want to book a brain MRI appointment.",
    "I need a chest CT scan.",
    "I would like an abdominal ultrasound.",
    "I need an ultrasound.",
]

print("\n=== TEST TRADUCTION + RECONNAISSANCE ===")

for sentence in sentences:
    inputs = tokenizer(
        sentence,
        return_tensors="pt",
        truncation=True,
        max_length=128,
    )

    outputs = model.generate(
        **inputs,
        max_new_tokens=128,
        num_beams=4,
    )

    translated = tokenizer.decode(
        outputs[0],
        skip_special_tokens=True,
    )

    result = decide_match(translated)

    print("\n" + "=" * 55)
    print("ANGLAIS :", sentence)
    print("FRANCAIS :", translated)
    print("STATUT MATCHING :", result.get("status"))
    print("EXAMEN :", result.get("exam"))
    print("RAISON :", result.get("reason"))
    print("RESERVATION AUTORISEE :", result.get("booking_authorized"))

    assert result.get("booking_authorized") is not True

print("\n=== TEST TERMINE ===")
